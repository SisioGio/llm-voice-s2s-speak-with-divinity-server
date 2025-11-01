import json
import os
import boto3
from botocore.exceptions import ClientError
import bcrypt
import jwt
import time
import random
import string
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from datetime import datetime, timedelta
import secrets
from boto3.dynamodb.conditions import Key
from decimal import Decimal
import stripe
dynamodb = boto3.resource('dynamodb')

USAGE_TABLE = os.getenv("USAGE_TABLE",'divinewhisper-UsageEntriesTable-13H3AB6TR7G5H')
USERS_TABLE = os.getenv("USERS_TABLE",'divinewhisper-UsersTable-1LX5LJE5XN4KS')

table_usage = dynamodb.Table(USAGE_TABLE)
table_users = dynamodb.Table(USERS_TABLE)

ses_client = boto3.client('ses')
dynamodb = boto3.resource('dynamodb')

stripe.api_key = os.getenv("STRIPE_SECRET")

def lambda_handler(event, context):
    # Determine the HTTP method
    method = event.get("httpMethod")

    if method == 'POST' and event['path'] == '/usage':
        return add_usage(event)
    if method == 'GET' and event['path'] == '/usage':
        return get_usage_this_cycle(event)
    if method == 'POST' and event['path'] =='/usage/billing':
        return create_checkout_session(event)
    else:
        return generate_response(400,{"msg":'Invalid route or method.','event':event})

def generate_response(statusCode,message):
    return {
        'statusCode': statusCode,
        'headers': {
                            'Access-Control-Allow-Headers': 'Content-Type',
                            'Access-Control-Allow-Origin': '*',
                            'Access-Control-Allow-Methods': 'OPTIONS,POST,GET'
                        },
        'body': json.dumps(message, cls=DecimalEncoder)
    }

def get_billing_cycle_dates(billing_start_date: str) -> tuple:
    start = datetime.strptime(billing_start_date, "%Y-%m-%d")
    today = datetime.utcnow()

    # Move the cycle forward until it includes today
    while start + relativedelta(months=1) <= today:
        start += relativedelta(months=1)
    
    end = start + relativedelta(months=1)
    return start, end

def add_usage(event):
    body =json.loads(event.get("body","{}"))
    email = event['requestContext']['authorizer']['principalId']
    
    seconds = body.get("seconds",0)
    if not email or not seconds:
        return generate_response(400,{"msg":"Email and seconds are required."})
    
    table_usage.put_item(Item={
        "email": email,
        "timestamp": datetime.utcnow().isoformat(),
        "seconds": seconds
    })
    return generate_response(200,{"msg":"Usage entry added successfully."})

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            # Convert to float or int depending on context
            return int(obj) if obj % 1 == 0 else float(obj)
        return super(DecimalEncoder, self).default(obj)
    

def get_usage_this_cycle(event):
    try:

        email = event['requestContext']['authorizer']['principalId']
        if not email:
            return generate_response(400,{"msg":"Email is required"})
        user = table_users.get_item(Key={"email":email})
        if 'Item' not in user:
            return generate_response(404,{"msg":"User not found"})
        billing_start_date = user['Item'].get("billing_start_date")
        if not billing_start_date:
            return generate_response(400,{"msg":"Billing start date not set for user."})
        start, end = get_billing_cycle_dates(billing_start_date)
        

        response = table_usage.query(
            KeyConditionExpression=Key('email').eq(email) & 
                                Key('timestamp').between(start.isoformat(), end.isoformat())
        )
        
        total_seconds = sum(entry['seconds'] for entry in response['Items'])
        seconds_available = user['Item'].get("seconds_available",0)
        seconds_left = seconds_available-total_seconds
        return generate_response(200,{"seconds":total_seconds,"start":start.isoformat(),"end":end.isoformat(),'seconds_available':seconds_available,'seconds_left':seconds_left})
    except Exception as e:
        return generate_response(500, {"msg":str(e)})
    
    
def create_checkout_session(event):
    try:
        body = json.loads(event.get("body","{}"))
        price_id = body.get("price_id")
        if not price_id:
            return generate_response(400,{"msg":"Price ID is required."})
        email = event['requestContext']['authorizer']['principalId']
        success_url = body.get("success_url","http://localhost:3000/billing?status=success")
        cancel_url = body.get("cancel_url","http://localhost:3000/billing?status=cancelled")
        session = stripe.checkout.Session.create(
            mode="subscription",
            payment_method_types=["card"],
            line_items=[
                {
                    "price": price_id,
                    "quantity": 1,
                }
            ],
            customer_email=email,  # or omit if you’ll pass customer
            
            success_url=success_url,
            cancel_url=cancel_url,
            billing_address_collection="auto",
            allow_promotion_codes=True,
            automatic_tahx={"enabled": True},   # optional
        )
        return generate_response(200,{"sessionId":session.id,'sessionUrl':session.url})
    
    
    except Exception as e:
        return generate_response(500,{"msg":str(e)})