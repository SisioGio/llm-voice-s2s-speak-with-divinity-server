
import requests

import json



url = 'https://5g8qin6qy0.execute-api.eu-central-1.amazonaws.com/prod/billing/session'

response = requests.post(url,{},headers={'Authorization':'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJlbWFpbCI6ImFsZXNzaW9naW92YW5uaW5pMjNAZ21haWwuY29tIiwiYXBpX2tleSI6bnVsbCwibmFtZSI6ImFsZXNzaW8iLCJ2ZXJpZmllZCI6ZmFsc2UsImxhc3RfbmFtZSI6Imdpb3Zhbm5pbmkiLCJyb2xlIjoiIiwiZXhwIjoxNzUyNDI0MTQxfQ.VyfALv4T82lU3XNzsiT13t83DbE3RhdQiiyO_z6kBFY'})


print(response.status_code)
print(response.text)