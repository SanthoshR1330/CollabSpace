import configparser
from pathlib import Path

import pyodbc


class PropertyUtil:
    @staticmethod
    def get_property_string():
        config = configparser.ConfigParser(interpolation=None)
        config.read(Path(__file__).parent.parent / "config.ini")
        db = config["database"]

        server = db["server"]
        if db.get("port"):
            server += f",{db['port']}"

        if db.get("username"):
            login = f"UID={db['username']};PWD={db['password']};"
        else:
            login = "Trusted_Connection=yes;"

        return (
            "DRIVER={ODBC Driver 18 for SQL Server};"
            f"SERVER={server};"
            f"DATABASE={db['database']};"
            f"{login}"
            "TrustServerCertificate=yes;"
        )


class DBConnection:
    connection = None

    @staticmethod
    def get_connection():
        if DBConnection.connection is None:
            DBConnection.connection = pyodbc.connect(
                PropertyUtil.get_property_string()
            )
        return DBConnection.connection
