"""One stack = one group of AWS resources, deployed and deleted together."""
import sys
from pathlib import Path

import aws_cdk as cdk
from aws_cdk import aws_apigatewayv2 as apigw
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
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

        # The code. It runs (and is billed) only while handling a request.
        api_fn = lambda_.Function(
            self, "ApiFn",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="handler.handler",  # file handler.py, function handler
            code=lambda_.Code.from_asset(str(HERE / "build")),  # made by build.sh
            memory_size=2048,  # more memory also means more CPU, which the solver needs
            timeout=cdk.Duration.seconds(29),  # the solver stops itself after 8
            environment={"TABLE_NAME": table.table_name},
            log_group=log_group,
        )

        # A Lambda may touch nothing by default. This allows it to use this one table.
        table.grant_read_write_data(api_fn)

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

        # Printed in the terminal after `cdk deploy`.
        cdk.CfnOutput(self, "ApiUrl", value=http_api.api_endpoint)
        cdk.CfnOutput(self, "LogGroupName", value=log_group.log_group_name)
