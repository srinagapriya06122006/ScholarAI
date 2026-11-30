import pymysql

# Connect to database
connection = pymysql.connect(
    host="127.0.0.1",
    user="root",
    password="Sri@2006",
    database="scholarship_dbb"
)
try:
    with connection.cursor() as cursor:
        cursor.execute("DESCRIBE Scholarship_AI_Ready")
        rows = cursor.fetchall()
        for r in rows:
            print(r)
finally:
    connection.close()
