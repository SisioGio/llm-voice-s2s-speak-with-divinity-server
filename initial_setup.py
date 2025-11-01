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
import secrets
ses_client = boto3.client('ses')
dynamodb = boto3.resource('dynamodb')


SECRET_KEY ="54353245345234534535tdfasdfadsfsdf2243252454t43adaf"
REFRESH_SECRET_KEY= "FSDNFJSANDFAJSDFURY34R5349856FDUNIDNSIFUHASFOIUSADFUIASYG!!!!\DF;DSF]S[GSG\DFG'D\FG]"
FRONTEND_BASE_URL = os.environ.get("FRONTEND_BASE_URL", "https://www.airbnb.finbotix.com")
JWT_EXPIRATION = int(os.environ.get('JWT_EXPIRATION', int(3600)))
ACCESS_TOKEN_EXPIRATION = int(os.environ.get('ACCESS_TOKEN_EXPIRATION',int(60*60*24*14)))



TABLE_NAME = "airbnb-template-UsersTable-GTAW8CV6F7EO"

table = dynamodb.Table(TABLE_NAME)






def get_object_by_email(email):
    res = table.get_item(Key={'email':email})
    if 'Item' in res:
        print(res)
        return res['Item']
    else:
        return None



def generate_jwt(payload) -> str:
    """Generate a JWT for either 'confirm' or 'reset' mode."""
    
    token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
    return token

  
def generate_url(path,token) -> str:
    url = f"{FRONTEND_BASE_URL}/{path}?token={token}"
    return url


def send_email(recipient, subject, body):
    
    try:
        # """Send email via SES."""
        response = ses_client.send_email(
            Source= os.environ.get('SES_SENDER_EMAIL','welcome@airbnb.finbotix.de'),
            Destination={'ToAddresses': [recipient]},
            Message={
                'Subject': {'Data': subject},
                'Body': {'Html': {'Data': body}}
            }
        )
        return response
    except Exception as e:
        print(e)
        return False
    
def hash_api_key(api_key):
    """Hash the API key using bcrypt."""
    return bcrypt.hashpw(api_key.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    
def invite_user(email,password,name,last_name):

    try:


        if get_object_by_email(email):
            print('User already exists')
            return None
        
        payload = {
        "email": email,
        'role':'admin',
        "exp": datetime.utcnow() + timedelta(seconds=int(JWT_EXPIRATION))
    }
        token = generate_jwt(payload)
        # Hash the password
        
        confirmation_url = generate_url('register',token)
        subject = "You have been added to Finbotix Solutions! Create Your Account Now"
        body = ACCOUNT_CONFIRMATION_TEMPLATE.replace("{{confirmation_url}}", confirmation_url)
        send_email(email, subject, body)


       
        return {'message': 'User invited successfully'}
        

    except Exception as e:
        return {'message': f'Error: {str(e)}'}
 

def refresh_access_token(event):
    try:
        body = json.loads(event['body'])
        refresh_token = body['refreshToken']
        
        # Decode and verify the refresh token
        try:
            payload = jwt.decode(refresh_token, REFRESH_SECRET_KEY, algorithms=['HS256'])
            email = payload.get('email')
        except jwt.ExpiredSignatureError:
            return {'message': 'Refresh token has expired'}
            
        except jwt.InvalidTokenError:
            return {'message': 'Invalid refresh token'}
            
        
        # Retrieve user from DynamoDB
        response = table.get_item(
            Key={'email': email}
        )
        
        if 'Item' not in response or response['Item'].get('refresh_token') != refresh_token:
            return {'message': 'Invalid refresh token'}
            
        
        # Generate new access token
        access_payload = {
            'email': email,
            'exp':datetime.utcnow() + timedelta(seconds=ACCESS_TOKEN_EXPIRATION)
        }
        access_token = jwt.encode(access_payload, SECRET_KEY, algorithm='HS256')
        
        # Generate new refresh token
        new_refresh_payload = {
            'email': email,
            'exp': datetime.utcnow() + timedelta(days=30)
        }
        new_refresh_token = jwt.encode(new_refresh_payload, REFRESH_SECRET_KEY, algorithm='HS256')
        
        # Update refresh token in DynamoDB
        table.update_item(
            Key={'email': email},
            UpdateExpression='SET refresh_token = :val1',
            ExpressionAttributeValues={
                ':val1': new_refresh_token
            }
        )
        return {'message': 'Access token refreshed', 'access_token': access_token, 'refreshToken': new_refresh_token}
        
    except ClientError as e:
        return {'message': f'Error: {str(e)}'}
        
EMAIL = "alessiogiovannini23@gmail.com"
PASSWORD='TEST'
NAME='ALESSIO'
LAST_NAME='GIOVANNINI'

ACCOUNT_CONFIRMATION_TEMPLATE ="""<!DOCTYPE html>
<html>
  <head>
    <meta charset="UTF-8" />
    <title>Confirm Your Registration</title>
    <style>
      body {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        background: linear-gradient(to right, #0f172a, #1e293b);
        color: white;
        padding: 30px;
        margin: 0;
      }
      .container {
        max-width: 600px;
        margin: 0 auto;
        background: #0f172a;
        border-radius: 12px;
        box-shadow: 0 0 15px rgba(59,130,246,0.5);
        padding: 40px;
      }
      h1 {
        color: #38bdf8;
        text-align: center;
      }
      p {
        line-height: 1.6;
        font-size: 16px;
      }
      .button {
        display: inline-block;
        margin-top: 30px;
        padding: 14px 28px;
        background: linear-gradient(to right, #3b82f6, #06b6d4);
        color: white;
        font-weight: bold;
        text-decoration: none;
        border-radius: 8px;
        text-align: center;
      }
      .footer {
        text-align: center;
        margin-top: 40px;
        font-size: 12px;
        color: #94a3b8;
      }
    </style>
  </head>
  <body>
    <div class="container">
      <h1>Welcome to Our B&B Platform 🚀</h1>
      <p>Hi there,</p>
      <p>Thank you for signing up! You're just one step away from unlocking powerful cold email generation capabilities.</p>
      <p>Please click the button below to confirm your registration:</p>
      <a href="{{confirmation_url}}" class="button">Confirm My Email</a>
      <p>If the button doesn't work, copy and paste the link below into your browser:</p>
      <p style="word-break: break-all;">{{confirmation_url}}</p>
      <div class="footer">
        © 2025 finbotix.de • All rights reserved.
      </div>
    </div>
  </body>
</html>"""
print(invite_user(EMAIL,PASSWORD,NAME,LAST_NAME))
