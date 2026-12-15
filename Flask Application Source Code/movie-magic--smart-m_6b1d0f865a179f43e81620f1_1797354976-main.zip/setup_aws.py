"""Run ONCE to create DynamoDB tables + seed movies + SNS topic.
Usage:  pip install boto3 && python setup_aws.py
Needs AWS keys locally (aws configure) OR run from EC2 with IAM role.
Prints the SNS_TOPIC_ARN to paste into .env
"""
import boto3, os
REGION = os.getenv("AWS_REGION", "ap-south-1")
ddb = boto3.resource("dynamodb", region_name=REGION)
sns = boto3.client("sns", region_name=REGION)

def create(name, key):
    t = ddb.create_table(TableName=name,
        KeySchema=[{"AttributeName": key, "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": key, "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST")
    t.wait_until_exists(); print("Created", name); return t

movies = create("mm_movies", "movie_id")
for n, k in [("mm_users","email"), ("mm_bookings","booking_id")]:
    try: create(n, k)
    except Exception: print("exists:", n)

# seed movies (same as in app.py) + poster paths
from app import SEED_MOVIES
POSTER = {"Avengers: Doomsday":"avengers-doomsday","Dune: Part Three":"dune-3","The Batman":"the-batman","Avengers: Secret Wars":"avengers-secret-wars","Ramayana: Part 1":"ramayana","The Odyssey":"the-odyssey","Spider-Man: Brand New Day":"spider-man","Spirit":"spirit"}
for m in SEED_MOVIES:
    m["poster"]=url_for_static(POSTER.get(m["title"],"spider-man")) if False else POSTER.get(m["title"],"spider-man")+".svg"
    movies.put_item(Item=m)
print("Seeded", len(SEED_MOVIES), "movies")

try:
    arn = sns.create_topic(Name="movie-magic-bookings")["TopicArn"]
except Exception as e:
    arn = f"ERROR: {e}"
print("\nSNS_TOPIC_ARN =", arn)
print("Now: SNS console > Topics > movie-magic-bookings > Create subscription > Email > confirm the email in your inbox.")
print("Paste the ARN into .env and the EC2 environment (or SSM) before deploying.")
