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
from boto3.dynamodb.conditions import Attr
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
    print(event['body'])

    if method == 'POST' and event['path'] =='/billing/payment':
        return payment_succeeded(event)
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





class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            # Convert to float or int depending on context
            return int(obj) if obj % 1 == 0 else float(obj)
        return super(DecimalEncoder, self).default(obj)
    
PRICES = {
    'price_1RkPudRHDoAaUZijb3DyqwmB':60,
    'price_1RkPtWRHDoAaUZij0vNPEjmW':30,
    'price_1RkPqaRHDoAaUZijY6syIZ0g':10
}

    
def payment_succeeded(event):
    try:
        body = json.loads(event.get("body","{}"))
        data = body['data']['object']
        billing_reason = data['billing_reason']
        customer_email = data['customer_email']
        new_start_iso = datetime.today().strftime("%Y-%m-%d")          # e.g. "2025-08-01"
        price_id =data['lines']['data'][0]['pricing']['price_details']['price']
        monthly_limit = PRICES.get(price_id)
        monthly_limit = Decimal(monthly_limit) 
        response = table_users.update_item(
        Key={"email": customer_email},

        # SET updates multiple attributes at once
        UpdateExpression="""
            SET billing_start_date = :start,
                minutes_available = :limit
        """,

        ExpressionAttributeValues={
            ":start": new_start_iso,
            ":limit": monthly_limit,
        },

        # Optional: only update if the user record exists
        ConditionExpression=Attr("email").exists(),

        # Return only the fields we changed
        ReturnValues="UPDATED_NEW",
      )
    
    
        # if billing_reason == 'subscription_create':
        return generate_response(200,{"msg":f"{billing_reason} for {customer_email}"})
        
    
    except Exception as e:
        return generate_response(500,{"msg":str(e)})