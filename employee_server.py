
import os

import mysql.connector

from dotenv import load_dotenv
from fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("Employee Information Server")


# --------------------------------------------------
# 1. MySQL Connection
# --------------------------------------------------

def get_db_connection():

    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "company_db"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD")
    )


# --------------------------------------------------
# 2. Employee Information Tool
# --------------------------------------------------

@mcp.tool()
def get_employee_information(
    employee_id: str,
    authenticated_employee_id: str,
    authenticated_role: str,
    information: str = "all"
) -> str:
    """
    Retrieve employee information with role-based authorization.
    """

    role = authenticated_role.lower().strip()

    # Authorization
    if role == "employee":

        if employee_id != authenticated_employee_id:
            return (
                "Access denied: You cannot access "
                "another employee's information."
            )

    elif role != "hr":

        return "Access denied: Invalid user role."

    # Permitted database columns
    allowed_columns = {
        "employee_id",
        "employee_name",
        "employee_email",
        "phone_number",
        "date_of_birth",
        "casual_leave",
        "sick_leave",
        "earned_leave"
    }

    # Validate requested information
    if information.lower().strip() == "all":

        columns = sorted(allowed_columns)

    else:

        columns = [
            item.strip().lower()
            for item in information.split(",")
        ]

        if not columns or any(not item for item in columns):
            return "Invalid information requested."

        if any(item not in allowed_columns for item in columns):
            return "Invalid information requested."

        columns = list(dict.fromkeys(columns))

    selected_columns = ", ".join(
        f"`{column}`" for column in columns
    )

    query = f"""
        SELECT {selected_columns}
        FROM employee_details
        WHERE employee_id = %s
    """

    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(query, (employee_id,))
        result = cursor.fetchone()

        if not result:
            return f"Employee {employee_id} not found."

        return "\n".join(
            f"{key}: {value}"
            for key, value in result.items()
        )

    except mysql.connector.Error as error:

        print(f"MySQL error: {error}")

        return "Database error. Unable to retrieve employee information."

    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()


# --------------------------------------------------
# 3. Start MCP Server
# --------------------------------------------------

if __name__ == "__main__":

    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8000
    )
