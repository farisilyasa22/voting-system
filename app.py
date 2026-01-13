from flask import Flask, request, jsonify
import redis
import psycopg2
import os

app = Flask(__name__)

#Redis Connection
redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=6379,
    decode_responses=True
)

#PostgreSQL connection
def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "postgres"),
        database=os.getenv("DB_NAME", "votingdb"),
        user=os.getenv("DB_USER", "admin"),
        password=os.getenv("DB_PASSWORD", "password")
    )

@app.route("/vote", methods=["POST"])
def vote():
    data = request.get_json()

    user_id = data.get("user_id")
    option = data.get("option")

    if option not in ["A", "B"]:
        return jsonify({"error": "Invalid option"}), 400
    
    #Prevent double voting
    if redis_client.get(f"user:{user_id}:voted"):
        return jsonify({"error": "User already voted"}), 403
    
    #Save to redis
    redis_client.incr(f"votes:{option}")
    redis_client.set(f"user:{user_id}:voted",1)

    #Save to PostgreSQL
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO votes (user_id, option) VALUES (%s, %s)",
        (user_id, option)
    )
    conn.commit()
    cur.close()
    conn.close()

    return jsonify({"message": "Vote recorded successfully"}), 200

@app.route("/health",methods=["GET"])
def health():
    return jsonify({"status":"UP"}),200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port= 5000)


