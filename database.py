
import mysql.connector

def get_connection():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Chinku*03",
        database="cyber_incident_db"
    )

    return connection
