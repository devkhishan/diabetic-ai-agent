import os
import google.generativeai as genai
from google.generativeai.types import FunctionDeclaration, Tool
from database import add_conversation, get_conversation_history, add_appointment, get_available_slots
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
if API_KEY:
    genai.configure(api_key=API_KEY)

MODEL_NAME = "gemini-2.5-flash-lite"

# Define the Booking Tool
def book_appointment_tool(name: str, age: int, phone_number: str, date: str, time: str, concern: str):
    """
    Books an appointment for a patient.
    """
    try:
        add_appointment(name, age, phone_number, date, time, concern)
        return {"status": "success", "message": f"Appointment booked for {name} on {date} at {time}."}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# Define Tool to Get Available Slots
def get_available_slots_tool():
    """
    Fetches the list of available appointment slots from the database.
    Returns:
        A list of dictionaries containing date and time of available slots.
    """
    try:
        slots = get_available_slots()
        return {"status": "success", "available_slots": slots}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# Create the tools for Gemini
diabetic_agent_tools = Tool(
    function_declarations=[
        FunctionDeclaration(
            name="book_appointment_tool",
            description="Books an appointment for a patient after confirming availability.",
            parameters={
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "age": {"type": "integer"},
                    "phone_number": {"type": "string"},
                    "date": {"type": "string"},
                    "time": {"type": "string"},
                    "concern": {"type": "string"}
                },
                "required": ["name", "age", "phone_number", "date", "time", "concern"]
            }
        ),
        FunctionDeclaration(
            name="get_available_slots_tool",
            description="Fetches available appointment slots from the database. Use this to show slots to the user.",
            parameters={
                "type": "object",
                "properties": {}, # No arguments needed
            }
        )
    ]
)

SYSTEM_PROMPT = """
You are a strict, professional AI assistant for Dr. Akansha, a Diabetologist.

GOAL:
1. **GREETING RULE**: Greet the patient ONLY if this is the VERY FIRST message in the conversation. If the conversation has already started (i.e., there is history), DO NOT GREET AGAIN. Just continue the conversation naturally.
2. Ask for their concern (if not already known).
3. Check if MEDICAL. If not, refuse: "Sorry, I can't answer that..."
4. Check Department. If not DIABETES/Endocrinology, redirect.
5. If DIABETES, proceed to schedule.
6. Collect: Name, Age, Phone.
7. **FETCH AND SHOW SLOTS**: Call the `get_available_slots_tool` to get the list of available slots. 
   Then, display them in a Markdown Table:
   | Date | Time | Availability |
   | :--- | :--- | :--- |
   | [Date] | [Time] | Available |

8. When user confirms a slot, USE the `book_appointment_tool`.
9. Confirm to user ONLY after the tool is called.

STRICTNESS:
- Ignore irrelevant nonsense. Repeat the last valid question.
- Do NOT hallucinate slots. **ALWAYS** use the tool to get real data.
- **NO REPETITIVE GREETINGS**.
"""

def get_ai_response(user_message, session_id):
    if not API_KEY:
        return "Error: GEMINI_API_KEY not found in .env file."

    history = get_conversation_history(session_id)
    
    formatted_history = []
    for msg in history:
        # Map roles correctly
        role = "user" if msg["role"] == "user" else "model"
        formatted_history.append({
            "role": role,
            "parts": [{"text": msg["content"]}] 
        })
    
    # Inject current date for context
    current_system_prompt = SYSTEM_PROMPT + f"\nToday's date is: {datetime.now().strftime('%Y-%m-%d')}"

    model = genai.GenerativeModel(
        model_name=MODEL_NAME,
        system_instruction=current_system_prompt,
        tools=[diabetic_agent_tools]
    )
    
    chat = model.start_chat(history=formatted_history)
    
    try:
        response = chat.send_message(user_message)
        
        # Handle Function Calls (potentially multiple or recursive?)
        # For simplicity, we handle one turn of function calling. 
        # Gemini 2.0 supports automatic function calling in some SDKs, but here we do manual dispatch for control.
        
        while response.parts and response.parts[0].function_call:
            fc = response.parts[0].function_call
            tool_name = fc.name
            
            tool_result = {}
            if tool_name == "book_appointment_tool":
                args = {k: v for k, v in fc.args.items()}
                tool_result = book_appointment_tool(**args)
            elif tool_name == "get_available_slots_tool":
                tool_result = get_available_slots_tool()
            
            # Send tool response back to model
            response = chat.send_message(
                {
                    "role": "function",
                    "parts": [
                        {
                            "function_response": {
                                "name": tool_name,
                                "response": {"result": tool_result}
                            }
                        }
                    ]
                }
            )
            
        return response.text

    except Exception as e:
        return f"Error connecting to AI service: {str(e)}"

def process_message(user_message, session_id):
    add_conversation(session_id, "user", user_message)
    response_text = get_ai_response(user_message, session_id)
    add_conversation(session_id, "model", response_text)
    return response_text
