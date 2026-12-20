"""One stack = one group of AWS resources, deployed and deleted together."""
import sys
from pathlib import Path

import aws_cdk as cdk
from aws_cdk import aws_apigatewayv2 as apigw
from aws_cdk import aws_cloudfront as cloudfront
from aws_cdk import aws_cloudfront_origins as origins
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_s3_deployment as s3deploy
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "api"))
from routes import ROUTES  # noqa: E402  (the API and API Gateway share one route list)


class ShaadiStack(cdk.Stack):
    def __init__(self, scope, construct_id, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        # Where print() output goes. Deleted after a week so logs never pile up.
        log_group = logs.LogGroup(
            self, "ApiLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=cdk.RemovalPolicy.DESTROY,
        )

        # The database. On-demand billing: pay per request, nothing while idle.
        table = dynamodb.Table(
            self, "Data",
            partition_key=dynamodb.Attribute(name="PK", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="SK", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            # `cdk destroy` deletes the data too. Good for a hackathon, wrong for production.
            removal_policy=cdk.RemovalPolicy.DESTROY,
        )

        # Holds the two pages and every published seats.json. Fully private: nobody can read it
        # directly, only through CloudFront below.
        site_bucket = s3.Bucket(
            self, "Site",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            removal_policy=cdk.RemovalPolicy.DESTROY,
            auto_delete_objects=True,  # lets `cdk destroy` remove a bucket that still has files
        )

        # A CDN: copies of our files in data centres near the guests, over HTTPS. Origin Access
        # Control (OAC) is the key CloudFront uses to read the private bucket.
        cdn = cloudfront.Distribution(
            self, "Cdn",
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3BucketOrigin.with_origin_access_control(site_bucket),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                # Keeps each file as long as its Cache-Control header says (60 s for ours).
                cache_policy=cloudfront.CachePolicy.CACHING_OPTIMIZED,
            ),
            default_root_object="index.html",  # https://<site>/ shows the planner
            price_class=cloudfront.PriceClass.PRICE_CLASS_200,  # includes India, skips the priciest regions
        )
        site_url = "https://" + cdn.distribution_domain_name

        # The code. It runs (and is billed) only while handling a request.
        api_fn = lambda_.Function(
            self, "ApiFn",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="handler.handler",  # file handler.py, function handler
            code=lambda_.Code.from_asset(str(HERE / "build")),  # made by build.sh
            memory_size=2048,  # more memory also means more CPU, which the solver needs
            timeout=cdk.Duration.seconds(29),  # the solver stops itself after 8
            environment={
                "TABLE_NAME": table.table_name,
                "BUCKET_NAME": site_bucket.bucket_name,
                "SITE_URL": site_url,
                # Which Claude model reads plain-words rules. Override with: cdk deploy -c modelId=...
                "BEDROCK_MODEL_ID": self.node.try_get_context("modelId") or "anthropic.claude-opus-5-5",
            },
            log_group=log_group,
        )

        # A Lambda may touch nothing by default. This allows it to use this one table.
        table.grant_read_write_data(api_fn)
        # ...and to write published files, but only under w/, so it can never overwrite the pages.
        site_bucket.grant_put(api_fn, "w/*")
        # ...and to ask Claude on Bedrock (the bedrock-mantle endpoint) to read rules. Model access
        # itself is switched on once in the Bedrock console.
        api_fn.add_to_role_policy(iam.PolicyStatement(
            actions=["bedrock-mantle:CreateInference"],
            resources=["*"],  # narrow to the model's ARN once it is known from the first deploy
        ))

        # The public URL. It forwards only the routes we declare.
        http_api = apigw.HttpApi(
            self, "HttpApi",
            create_default_stage=False,
            # Lets our web pages, which live on another domain, call this API.
            cors_preflight=apigw.CorsPreflightOptions(
                allow_origins=["*"],
                allow_headers=["authorization", "content-type"],
                allow_methods=[apigw.CorsHttpMethod.ANY],
            ),
        )
        # Anyone can call POST /events, so cap the request rate to protect our credits.
        http_api.add_stage(
            "Live", stage_name="$default", auto_deploy=True,
            throttle=apigw.ThrottleSettings(rate_limit=20, burst_limit=40),
        )
        integration = HttpLambdaIntegration("ApiIntegration", api_fn)
        for route in ROUTES:
            method, path = route.split(" ")
            http_api.add_routes(path=path, methods=[apigw.HttpMethod(method)], integration=integration)

        # Uploads the pages on every deploy. config.js is written here, because the API address
        # is only known once AWS has created the API.
        s3deploy.BucketDeployment(
            self, "Pages",
            destination_bucket=site_bucket,
            sources=[
                s3deploy.Source.asset(str(HERE / "pages")),  # made by build.sh
                s3deploy.Source.data(
                    "config.js", f'window.SHAADI_CONFIG = {{ apiUrl: "{http_api.api_endpoint}" }};\n'),
            ],
            exclude=["w/*"],  # files no longer in pages/ are deleted, but never published plans
            cache_control=[s3deploy.CacheControl.from_string("public, max-age=60")],
            distribution=cdn,  # tell CloudFront to drop its old copies after each deploy
            distribution_paths=["/*"],
            wait_for_distribution_invalidation=False,  # don't make `cdk deploy` wait for it
        )

        # Printed in the terminal after `cdk deploy`.
        cdk.CfnOutput(self, "SiteUrl", value=site_url)
        cdk.CfnOutput(self, "ApiUrl", value=http_api.api_endpoint)
        cdk.CfnOutput(self, "LogGroupName", value=log_group.log_group_name)
