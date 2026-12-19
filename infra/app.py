"""CDK entry point: this Python runs on your laptop and only *describes* AWS resources."""
import aws_cdk as cdk

from stack import ShaadiStack

app = cdk.App()
ShaadiStack(app, "ShaadiSeating")  # account and region come from your CLI profile
app.synth()  # writes the CloudFormation template to cdk.out/
