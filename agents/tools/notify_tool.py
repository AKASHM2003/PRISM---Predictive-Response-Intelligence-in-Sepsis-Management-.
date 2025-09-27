from langchain.tools import tool
import json

@tool
def notify_clinicians(message_json: str) -> str:
    """
    Notify clinicians with a message.

    Parameters:
    - message_json (str): JSON string containing notification details

    Returns:
    - str: Confirmation message
    """
    try:
        message = json.loads(message_json)
        # Here you would integrate with actual notification system (email, SMS, etc.)
        # For now, just simulate notification
        print(f"Notification sent to clinicians: {message}")
        return "Notification sent successfully."
    except Exception as e:
        return f"Notification failed: {str(e)}"
