import os
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from langchain_core.prompts import ChatPromptTemplate
from langchain.agents import create_tool_calling_agent, AgentExecutor
from dotenv import load_dotenv

# --- CONFIGURATION ---
load_dotenv() # Load environment variables from .env file

NEON_DB_URL = os.getenv("NEON_DB_URL")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Set the key for LangChain components
os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY

app = FastAPI()

# --- DATABASE UTILS ---
def db_query(sql, params=None):
    with psycopg2.connect(NEON_DB_URL) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params or ())
            return cur.fetchall() if cur.description else []

def db_execute(sql, params=None):
    with psycopg2.connect(NEON_DB_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            conn.commit()

# --- TOOLS ---
@tool
def get_course_schedule_db(course_name: str) -> str:
    """Fetch course schedule (days, time, start date) from the database."""
    rows = db_query("""
        SELECT c.course_name, cs.days, cs.time_ist, cs.start_date
        FROM courses c
        JOIN course_schedules cs ON cs.course_id = c.course_id
        WHERE LOWER(c.course_name) = LOWER(%s) LIMIT 1;
    """, (course_name,))
    if not rows: return f"Schedule not found for '{course_name}'."
    r = rows[0]
    return f"{r['course_name']}: {r['days']} | {r['time_ist']} | Starts: {r['start_date']}"

@tool
def get_student_orders(email: str) -> str:
    """Fetch the last 5 orders and payment status for a specific student email."""
    rows = db_query("""
        SELECT c.course_name, o.amount_paid_inr, o.payment_status
        FROM students s
        JOIN orders o ON o.student_id = s.student_id
        JOIN courses c ON c.course_id = o.course_id
        WHERE LOWER(s.email) = LOWER(%s) ORDER BY o.created_at DESC LIMIT 5;
    """, (email,))
    if not rows: return f"No orders found for {email}."
    return "Orders:\n" + "\n".join([f"- {r['course_name']} | ₹{r['amount_paid_inr']} | {r['payment_status']}" for r in rows])

@tool
def create_ticket(email: str, category: str, description: str) -> str:
    """Create a human support ticket for issues like PAYMENT, ACCESS, or SCHEDULE."""
    student = db_query("SELECT student_id FROM students WHERE LOWER(email)=LOWER(%s) LIMIT 1;", (email,))
    if not student: return "Student email not registered."
    
    db_execute("""
        INSERT INTO support_tickets (student_id, category, status, description)
        VALUES (%s, %s, 'OPEN', %s);
    """, (student[0]['student_id'], category.upper(), description))
    return f"Success: Ticket created for category {category}."

@tool
def list_students() -> str:
    """List all registered students and their emails."""
    rows = db_query("SELECT name, email FROM students LIMIT 20;")
    if not rows: return "No students found in the database."
    return "Registered Students:\n" + "\n".join([f"- {r['name']} ({r['email']})" for r in rows])

# --- SPECIALISTS ---
llm = ChatOpenAI(model_name="gpt-4o-mini", temperature=0)

acad_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are the Academic Expert. Handle course schedules and timing only."),
    ("human", "{input}"), ("placeholder", "{agent_scratchpad}")
])
acad_exec = AgentExecutor(agent=create_tool_calling_agent(llm, [get_course_schedule_db], acad_prompt), tools=[get_course_schedule_db])

supp_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are Support Support. Handle orders, ticket creation and listing students."),
    ("human", "{input}"), ("placeholder", "{agent_scratchpad}")
])
supp_tools = [get_student_orders, create_ticket, list_students]
supp_exec = AgentExecutor(agent=create_tool_calling_agent(llm, supp_tools, supp_prompt), tools=supp_tools)

# --- SUPERVISOR ---
@tool
def call_academic_agent(query: str) -> str:
    """Delegate queries about course timings or batch schedules."""
    return acad_exec.invoke({"input": query})["output"]

@tool
def call_support_agent(query: str) -> str:
    """Delegate queries about order status, payments, or raising tickets or listing students."""
    return supp_exec.invoke({"input": query})["output"]

supervisor_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are the Supervisor. Route the user query to the Specialist tools. "
               "Do not answer yourself. If query is done, summarize the result."),
    ("human", "{input}"), ("placeholder", "{agent_scratchpad}")
])

super_tools = [call_academic_agent, call_support_agent]
supervisor_exec = AgentExecutor(
    agent=create_tool_calling_agent(llm, super_tools, supervisor_prompt), 
    tools=super_tools
)

# --- API ROUTES ---
class ChatRequest(BaseModel):
    message: str

@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        response = supervisor_exec.invoke({"input": request.message})
        return {"output": response["output"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
