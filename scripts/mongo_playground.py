# MongoDB playground. Run this BEFORE touching the real app.
import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()  # copies values from your .env file into environment variables

uri = os.environ["MONGODB_URI"]  # connection string (address + username + password)
db_name = os.environ.get("MONGODB_DB", "oralguard")

client = MongoClient(uri, serverSelectionTimeoutMS=5000)
client.admin.command("ping")  # asks the server: are you there? Fails fast if blocked
print("1) Connected to Atlas")

db = client[db_name]  # a database (created automatically on the first write)
notes = db["playground"]  # a collection (think: a table of documents)

result = notes.insert_one({"text": "hello mongo", "created_at": datetime.now(timezone.utc)})
print("2) Inserted a document with _id:", result.inserted_id)

doc = notes.find_one({"_id": result.inserted_id})
print("3) Read it back:", doc)

notes.update_one({"_id": result.inserted_id}, {"$set": {"text": "updated!"}})
print("4) After update, text is:", notes.find_one({"_id": result.inserted_id})["text"])

print("5) Documents in collection:", notes.count_documents({}))

input("Open Atlas > Database > Browse Collections > oralguard > playground, then press Enter to delete it...")

notes.delete_one({"_id": result.inserted_id})
print("6) Deleted. Documents now:", notes.count_documents({}))

client.close()