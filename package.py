import json
from pathlib import Path

resources = {}
def add(name, kind, **props):
    resources[name] = {"Type": "AWS::" + kind, "Properties": props}
    return {"Ref": name}

def arn(name):
    return {"Fn::GetAtt": [name, "Arn"]}

table = add("Tickets","DynamoDB::Table", BillingMode="PAY_PER_REQUEST",
    AttributeDefinitions=[dict(AttributeName="code", AttributeType="S")],
    KeySchema=[dict(AttributeName="code",KeyType="HASH")],
    TimeToLiveSpecification=dict(AttributeName="expires",Enabled=True))
logs = add("Logs","Logs::LogGroup",RetentionInDays=7)
role = add("ExecutionRole","IAM::Role",AssumeRolePolicyDocument={
    "Version":"2012-10-17","Statement":[dict(Effect="Allow",Principal={"Service":"lambda.amazonaws.com"},Action="sts:AssumeRole")]},
    Policies=[dict(PolicyName="TicketAccess",PolicyDocument={"Version":"2012-10-17","Statement":[
        dict(Effect="Allow",Action=["dynamodb:GetItem","dynamodb:PutItem"],Resource=arn("Tickets")),
        dict(Effect="Allow",Action=["logs:CreateLogStream","logs:PutLogEvents"],Resource=arn("Logs"))]})])
code=Path("index.py").read_text()+"\nPAGE = "+repr(Path("index.html").read_text())+"\n"
fn=add("Desk","Lambda::Function",Runtime="python3.13",Handler="index.handler",Timeout=10,
    Role=arn("ExecutionRole"),LoggingConfig=dict(LogGroup=logs),
    Environment=dict(Variables=dict(TABLE=table)),Code=dict(ZipFile=code))
api=add("Api","ApiGatewayV2::Api",Name={"Ref":"AWS::StackName"},ProtocolType="HTTP")
integration=add("Integration","ApiGatewayV2::Integration",ApiId=api,IntegrationType="AWS_PROXY",
    IntegrationUri=arn("Desk"),PayloadFormatVersion="2.0",IntegrationMethod="POST")
for name,key in [("Home","GET /"),("Create","POST /tickets"),("Lookup","POST /lookup")]:
    add(name,"ApiGatewayV2::Route",ApiId=api,RouteKey=key,Target={"Fn::Join":["",["integrations/",integration]]})
add("Invoke","Lambda::Permission",FunctionName=fn,Action="lambda:InvokeFunction",Principal="apigateway.amazonaws.com",
    SourceArn={"Fn::Sub":"arn:${AWS::Partition}:execute-api:${AWS::Region}:${AWS::AccountId}:${Api}/*/*/*"})
add("Stage","ApiGatewayV2::Stage",ApiId=api,StageName="$default",AutoDeploy=True,
    DefaultRouteSettings=dict(ThrottlingBurstLimit=6,ThrottlingRateLimit=2))
resources["Stage"]["DependsOn"]=["Home","Create","Lookup","Invoke"]
template=dict(AWSTemplateFormatVersion="2010-09-09",Description="Deskline - public IT service desk training demo",Resources=resources,
    Outputs=dict(WebsiteURL=dict(Value={"Fn::GetAtt":["Api","ApiEndpoint"]}),TicketTable=dict(Value=table),LogGroup=dict(Value=logs)))
Path("Deskline.json").write_text(json.dumps(template,indent=2))
