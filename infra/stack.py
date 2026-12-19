"""One stack = one group of AWS resources, deployed and deleted together."""
from pathlib import Path

import aws_cdk as cdk
from aws_cdk import aws_apigatewayv2 as apigw
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration

API_DIR = str(Path(__file__).parent.parent / "api")


class ShaadiStack(cdk.Stack):
    def __init__(self, scope, construct_id, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        # Where print() output goes. Deleted after a week so logs never pile up.
        log_group = logs.LogGroup(
            self, "ApiLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=cdk.RemovalPolicy.DESTROY,
        )

        # The code. It runs (and is billed) only while handling a request.
        api_fn = lambda_.Function(
            self, "ApiFn",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="handler.handler",  # file handler.py, function handler
            code=lambda_.Code.from_asset(API_DIR),  # zipped and uploaded for us
            timeout=cdk.Duration.seconds(10),
            log_group=log_group,
        )

        # The public URL. It forwards only the routes we declare.
        http_api = apigw.HttpApi(self, "HttpApi")
        http_api.add_routes(
            path="/health",
            methods=[apigw.HttpMethod.GET],
            integration=HttpLambdaIntegration("ApiIntegration", api_fn),
        )

        # Printed in the terminal after `cdk deploy`.
        cdk.CfnOutput(self, "ApiUrl", value=http_api.api_endpoint)
        cdk.CfnOutput(self, "LogGroupName", value=log_group.log_group_name)
