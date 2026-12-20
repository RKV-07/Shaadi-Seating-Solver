"""AWS infrastructure for the public Lambda-hosted Shaadi Seating application."""
import sys
from pathlib import Path

import aws_cdk as cdk
from aws_cdk import aws_apigatewayv2 as apigw
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as s3
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "api"))
from routes import ROUTES  # noqa: E402


class ShaadiStack(cdk.Stack):
    def __init__(self, scope, construct_id, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        # Preserve the original construct IDs so existing resources are updated in place.
        log_group = logs.LogGroup(
            self, "ApiLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=cdk.RemovalPolicy.DESTROY,
        )

        table = dynamodb.Table(
            self, "Data",
            partition_key=dynamodb.Attribute(name="PK", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="SK", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=cdk.RemovalPolicy.DESTROY,
        )

        # Private bucket stores only published seating data. Website pages are packaged in Lambda.
        site_bucket = s3.Bucket(
            self, "Site",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            removal_policy=cdk.RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )

        api_fn = lambda_.Function(
            self, "ApiFn",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="handler.handler",
            code=lambda_.Code.from_asset(str(HERE / "build")),
            memory_size=2048,
            timeout=cdk.Duration.seconds(29),
            environment={
                "TABLE_NAME": table.table_name,
                "BUCKET_NAME": site_bucket.bucket_name,
                "BEDROCK_MODEL_ID": self.node.try_get_context("modelId") or "anthropic.claude-opus-5-5",
            },
            log_group=log_group,
        )

        table.grant_read_write_data(api_fn)
        site_bucket.grant_put(api_fn, "w/*")
        site_bucket.grant_read(api_fn, "w/*")
        api_fn.add_to_role_policy(iam.PolicyStatement(
            actions=["bedrock-mantle:CreateInference"],
            resources=["*"],
        ))

        http_api = apigw.HttpApi(
            self, "HttpApi",
            create_default_stage=False,
            cors_preflight=apigw.CorsPreflightOptions(
                allow_origins=["*"],
                allow_headers=["authorization", "content-type"],
                allow_methods=[apigw.CorsHttpMethod.ANY],
            ),
        )
        http_api.add_stage(
            "Live", stage_name="$default", auto_deploy=True,
            throttle=apigw.ThrottleSettings(rate_limit=20, burst_limit=40),
        )
        integration = HttpLambdaIntegration("ApiIntegration", api_fn)
        for route in ROUTES:
            method, path = route.split(" ", 1)
            http_api.add_routes(path=path, methods=[apigw.HttpMethod(method)], integration=integration)

        # Both public pages and all application API routes share this HTTPS origin.
        cdk.CfnOutput(self, "SiteUrl", value=http_api.api_endpoint)
        cdk.CfnOutput(self, "ApiUrl", value=http_api.api_endpoint)
        cdk.CfnOutput(self, "LogGroupName", value=log_group.log_group_name)