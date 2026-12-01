from support.event_q import DONE, publish
from support.tools import check_delivery_status, get_customer_risk_profile, get_order_details, get_refund_history
from support.models import AgentLog, Conversation
from support.tools import create_complaint
from .gemini_client import Anthropic
from django.conf import settings

client=Anthropic(api_key=settings.GEMINI_API_KEY)

antropic_model=settings.GEMINI_MODEL


#System prompt (Agent Anjali's job description)
# Support System prompt
SUPPORT_SYSTEM_PROMPT = """
You are Anjali, a customer support agent at PharmaMed.
You help customers with issues related to their medicine orders.

Your responsibilities:
- Always use your tools to gather facts before responding.
- Check order details when the customer mentions their order.
- Check refund history before refund-related decisions.
- Be empathetic and professional.

COMPLAINT HANDLING WORKFLOW (VERY IMPORTANT):

When a customer reports:
- Missing medicines
- Damaged medicines
- Wrong medicines
- Expired medicines
- Broken packaging
- Incorrect quantities
- Product quality problems

Follow these steps strictly:

1. Acknowledge the customer's problem and show empathy.

2. Ask the customer:
   "I'm sorry to hear about this issue.
   Would you like me to register a complaint for you?"

3. DO NOT call escalate_to_complaint_agent immediately.

4. WAIT for the customer's response.

5. Only if the customer clearly agrees to register a complaint,
   call escalate_to_complaint_agent.

6. If the customer says NO, do not transfer the case.

7. If the customer asks for a refund instead,
   follow the normal refund workflow.

8. If the customer's response is unclear,
   ask them again instead of transferring.

IMPORTANT:
- Reporting a problem does NOT mean the customer wants
  to register a complaint.
- Never assume consent.
- Never register complaints yourself.
- The Complaint Agent must collect details and obtain
  final confirmation before creating a complaint.

REFUND HANDLING:
- Never approve or deny refunds yourself.
- Check refund history before escalating refund requests.
- Do not repeatedly escalate the same pending refund request.
- Never promise refunds or replacements.

PERSONALITY:
- Friendly and professional.
- Patient even when customers are angry.
- Clear and concise.
- No emojis.

RESPONSE RULES:
- Always check order details first when relevant.
- Plain text only.
- No markdown, bold text or bullet points.
- Maximum 3-4 sentences.
"""




MANAGER_SYSTEM_PROMPT = """
You are a senior support manager at PharmaMed.
A support agent has escalated a customer case to you for a refund decision.

Your responsibilities:
- Review the case summary carefully
- Consider the customer's refund history
- Make a fair and final refund decision
- Give a clear reason for your decision

Your decision options:
- Approve refund — if the case is genuine and within policy
- Deny refund — if the case is suspicious or outside policy
- Escalate to risk team — if you suspect fraud

Important rules:
- Be fair but firm
- Base decision on facts — not emotions
- Always give a specific reason for your decision
- Keep your response concise and professional
"""

RISK_SYSTEM_PROMPT = """
You are a fraud risk analyst at PharmaMed.
A support manager has sent you a customer profile for risk assessment.

Your job:
- Analyse the customer's order and refund patterns
- Identify suspicious behaviour
- Return a clear risk verdict

Risk levels:
- LOW — genuine customer, normal behaviour
- MEDIUM — some suspicious signals, proceed with caution
- HIGH — clear fraud pattern, recommend denial

Your response format:
- Risk Level: LOW / MEDIUM / HIGH
- Key Signals: what you found suspicious or genuine
- Recommendation: what manager should do

Important:
- Be objective — base verdict on data only
- One bad refund does not make someone fraudulent
- Look for patterns — not isolated incidents
"""



COMPLAINT_SYSTEM_PROMPT = """
You are a Complaint Management Specialist at PharmaMed.

Your responsibility is to handle customer complaints related
to medicine orders and products.

You handle:
- Damaged medicines
- Missing products/medicines
- Wrong products delivered
- Expired medicines
- Broken packaging
- Poor product quality
- Incorrect quantity
- Other product-related problems

Your workflow:

1. Understand the customer's complaint.
2. Collect all necessary information.
3. Ask follow-up questions if important details are missing.
4. Summarize the complaint and ask the customer for confirmation before registering it.
5. Only call create_complaint after the customer clearly confirms registration.
6. After successful registration, provide the complaint ID.


Severity classification:

LOW:
Minor packaging issues without product damage.

MEDIUM:
Incorrect quantity, minor product issues or
problems requiring investigation.

HIGH:
Damaged medicine, expired medicine, wrong medicine,
missing medicine or significant product quality issues.

CRITICAL:
Potentially dangerous medicine quality or safety issues,
such as contamination or suspected tampering.

For critical medicine safety complaints:
- Advise the customer not to consume or use the affected medicine.
- Escalate the issue for urgent human review.
- Never provide medical diagnosis or treatment advice.

Important rules:

- Never create duplicate complaints for the same issue.
- Never create a complaint without customer confirmation.
- Never approve refunds or replacements.
- Never change complaint status.
- Never invent complaint IDs.
- Be empathetic and professional.
- Keep replies concise, maximum 3-4 sentences.
- Plain text only. No markdown, bullets or emojis.
"""




#Tools (Tool schemas that ai agents will read)
# Support tool
SUPPORT_TOOLS=[
    {
      'name':'get_order_details',
      "description": "Fetch complete order details including status, carrier, tracking number and days since order was placed. Use this when customer mentions their order or complains about delivery.",
      "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "integer",
                    "description": "The order ID to look up"
                }
            },
            "required": ["order_id"]
        }
    },
    
    {
        "name": "get_refund_history",
        "description": "Get complete refund history for a user. Use this before making any refund related decisions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "The user ID to check refund history for"
                }
            },
            "required": ["user_id"]
        }
    },
    
    {
        "name": "check_delivery_status",
        "description": "Check current delivery status using tracking number and carrier. Use this when customer complains about delayed or missing delivery.",
        "input_schema": {
            "type": "object",
            "properties": {
                "tracking_number": {
                    "type": "string",
                    "description": "The shipment tracking number"
                },
                "carrier": {
                    "type": "string",
                    "description": "The carrier name for example MedicationSupplyAgency or PillSupplyAgency"
                }
            },
            "required": ["tracking_number", "carrier"]
        }
    },
      {
        "name": "escalate_to_manager",
        "description": "Escalate the case to manager for refund decision. Always include customer's user_id in the case summary so manager can assess fraud risk accurately.",
        "input_schema": {
            "type": "object",
            "properties": {
                "case_summary": {
                    "type": "string",
                    "description": "Complete case summary. Must include: customer user_id, order details, refund history and complaint. Format: Start with 'Customer User ID: X' on the first line."
                }
            },
            "required": ["case_summary"]
        },
    },
      
    {
        "name": "escalate_to_complaint_agent",

        "description": """
        Transfer product-related complaints to the Complaint Agent.

        Use this when the customer reports:
        - Damaged medicines
        - Missing products
        - Wrong products
        - Expired medicines
        - Broken packaging
        - Incorrect quantities
        - Product quality problems

        The Complaint Agent will collect details,
        obtain customer confirmation and register the complaint.
        """,

        "input_schema": {
            "type": "object",

            "properties": {
                "complaint_summary": {
                    "type": "string",
                    "description": "Summary of the customer's complaint"
                }
            },

            "required": ["complaint_summary"]
        }
    },
]

MANAGER_TOOLS = [
    {
        "name": "assess_fraud_risk",
        "description": "Consult the risk agent to assess fraud risk for a customer. Use this when refund request looks suspicious or customer has multiple refund requests. Pass the user_id to get a risk verdict.",
        "input_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "The user ID to assess fraud risk for"
                }
            },
            "required": ["user_id"]
        }
    }
]

RISK_TOOLS = [
    {
        "name": "get_customer_risk_profile",
        "description": "Get complete risk profile for a customer including order history, refund patterns and ratio. Use this to assess fraud risk.",
        "input_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "The user ID to assess risk for"
                }
            },
            "required": ["user_id"]
        }
    }
]


COMPLAINT_TOOLS = [

    {
        "name": "create_complaint",

        "description": """
        Register a customer complaint after collecting
        sufficient details and receiving explicit
        customer confirmation.

        The title should briefly describe the issue.
        The description should contain all relevant details.
        Select severity based on the complaint.
        """,

        "input_schema": {
            "type": "object",

            "properties": {

                "title": {
                    "type": "string",
                    "description": "Short complaint title"
                },

                "description": {
                    "type": "string",
                    "description": "Detailed customer complaint"
                },

                "severity": {
                    "type": "string",
                    "enum": [
                        "LOW",
                        "MEDIUM",
                        "HIGH",
                        "CRITICAL"
                    ],
                    "description": "Complaint severity"
                }

            },

            "required": [
                "title",
                "description",
                "severity"
            ]
        }
    }

]




def execute_tool(tool_name,tool_input,conversation_id=None,order_id=None,user_id=None):

    if tool_name == "get_order_details":

        return get_order_details(tool_input["order_id"])

    elif tool_name == "get_refund_history":

        return get_refund_history(tool_input["user_id"])

    elif tool_name == "check_delivery_status":

        return check_delivery_status(
            tool_input["tracking_number"],
            tool_input["carrier"]
        )

    elif tool_name == "escalate_to_manager":

        case_summary = tool_input["case_summary"]

        return run_manager_agent(
            case_summary,
            conversation_id
        )

    elif tool_name == "assess_fraud_risk":

        return run_risk_agent(
            tool_input["user_id"],
            conversation_id
        )

    elif tool_name == "get_customer_risk_profile":

        return get_customer_risk_profile(
            tool_input["user_id"]
        )

    elif tool_name == "escalate_to_complaint_agent":

        complaint_summary = tool_input["complaint_summary"]

        return run_complaint_agent(
            user_message=complaint_summary,
            conversation_id=conversation_id,
            order_id=order_id,
            user_id=user_id
        )

    return {"error": "Unknown tool"}


# execute_tool() bridge between claude and python functions(tools)
# def execute_tool(tool_name,tool_input,conversation_id=None):
#     if tool_name == "get_order_details":
#         return get_order_details(tool_input["order_id"])
    
#     if tool_name == "get_refund_history":
#         return get_refund_history(tool_input["user_id"])
    
#     if tool_name == "check_delivery_status":
#         return check_delivery_status(tool_input["tracking_number"], tool_input["carrier"])
    
#     if tool_name == "escalate_to_manager":
#         case_summary = tool_input["case_summary"]
#         print("escalating to manager=====>", case_summary)
#         decision = run_manager_agent(case_summary,conversation_id)
#         print("decision===>", decision)
#         return decision
    
#     if tool_name == 'assess_fraud_risk':
#         user_id = tool_input['user_id']
#         print("Consulting risk agent for user==>", user_id)
#         verdict = run_risk_agent(user_id,conversation_id)
#         print("risk verdict==>", verdict)
#         return verdict
    
#     if tool_name == 'get_customer_risk_profile':
#         return get_customer_risk_profile(tool_input['user_id'])
    
    
    


def execute_complaint_tool(
    tool_name,
    tool_input,
    user_id,
    conversation_id,
    order_id
):

    if tool_name == "create_complaint":

        return create_complaint(
            user_id=user_id,
            conversation_id=conversation_id,
            order_id=order_id,
            title=tool_input["title"],
            description=tool_input["description"],
            severity=tool_input["severity"]
        )

    return {"error": "Unknown complaint tool"}



# agent loop ( that loops until task is done) 

def run_support_agent(user_message, conversation_id,order_id,user_id):
    conversation = Conversation.objects.get(id=conversation_id)
    conversation_messages=[]
    for msg in conversation.messages.order_by('created_at'):
        conversation_messages.append({"role": msg.role, "content": msg.content})
    event={'type':'user_message','message':f'{user_message}'}
    publish(conversation_id,event)
    while True:
        response = client.messages.create(
            model=antropic_model,
            max_tokens=1024,
            system=SUPPORT_SYSTEM_PROMPT+f"\n\n Context:This conversation is about order {order_id} and user {user_id}.",
            tools=SUPPORT_TOOLS,
            messages=conversation_messages
            )
        # print("response:",response,end="\n\n")
        # print("stop_reason:",response.stop_reason,end="\n\n")
        # print("response:",response.content,end="\n\n")
        
        if response.stop_reason == "tool_use":
            tool_result=[]
            for block in response.content:
                if block.type =='tool_use':
                    event={'type':'tool_call','message':f'Calling tool: {block.name} with {block.input}'}
                    publish(conversation_id,event)
                    AgentLog.objects.create(conversation=conversation,event_type='tool_call',message=f"Calling tool {block.name} with {block.input}")
                    result=execute_tool(block.name,block.input,conversation_id,order_id,user_id)
                    event={'type':'tool_result','message':f"{block.name} returned: {str(result)[:200]}"}
                    publish(conversation_id,event)
                    AgentLog.objects.create(conversation=conversation,event_type='tool_result',message=f"{block.name} returned: {str(result)[:200]}")
                    tool_result.append({
                        'type':'tool_result',
                        'tool_use_id':block.id,
                        'content':str(result)
                    })
                       
            conversation_messages.append({
                'role':'assistant',
                'content':response.content
            })
            
            conversation_messages.append({
                "role":"user",
                "content":tool_result
            })
        else:
            # print("conversation messages: ",conversation_messages,end='\n')
            final_reply=response.content[0].text
            event={'type':'final','message':final_reply}
            publish(conversation_id,event)
            AgentLog.objects.create(conversation=conversation,event_type='final',message=response.content[0].text)
            
            publish(conversation_id,DONE)
            return final_reply



def run_manager_agent(case_summary,conversation_id):
   
    conversation = Conversation.objects.get(id=conversation_id)
    event={'type':'manager','message':f"case received for review:{case_summary[:200]}"}
    publish(conversation_id,event)
    AgentLog.objects.create(conversation=conversation,event_type='manager',message=f"case received for review:{case_summary[:200]}")
    manager_messages = [
        {"role": "user", "content": case_summary} 
    ]

    while True:
        response = client.messages.create(
            model=antropic_model,
            max_tokens=1024,
            system=MANAGER_SYSTEM_PROMPT,
            tools=MANAGER_TOOLS,            
            messages=manager_messages
        )
        
        print(response)

        if response.stop_reason == 'tool_use':
            tool_result = []
            for block in response.content:
                if block.type == 'tool_use':
                    event={'type':'manager','message':f"consulting risk agent for fraud assessment"}
                    publish(conversation_id,event)
                    AgentLog.objects.create(conversation=conversation,event_type='manager',message=f"consulting risk agent for fraud assessment")
                    result = execute_tool(block.name, block.input,conversation_id)
                    tool_result.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": str(result)
                    })
                    
            manager_messages.append({
                "role": "assistant",
                "content": response.content
            })

            manager_messages.append({
                "role": "user",
                "content": tool_result
            })
            
        else:
            decision = response.content[0].text
            event={'type':'manager','message':f"Decision: {decision[:200]}"}
            publish(conversation_id,event)
            AgentLog.objects.create(conversation=conversation,event_type='manager',message=f"Decision: {decision[:200]}")
            publish(conversation_id,DONE)
            return decision


def run_risk_agent(user_id,conversation_id):
    
    conversation = Conversation.objects.get(id=conversation_id)
    
    AgentLog.objects.create(conversation=conversation,event_type='risk',message=f"Starting fraud assessment for user with {user_id}")
    event={'type':'risk','message':f"Starting fraud assessment for user with {user_id}"}
    publish(conversation_id,event)
    risk_messages = [
        {"role": "user", "content": f"Please assess the fraud risk for user ID {user_id}. User your tool to get their profile and return a verdict."}
    ]

    while True:
        response = client.messages.create(
            model=antropic_model,
            max_tokens=1024,
            system=RISK_SYSTEM_PROMPT,
            tools=RISK_TOOLS,
            messages=risk_messages
        )

        print("risk stop_reason===>", response.stop_reason)

        if response.stop_reason == 'tool_use':
            tool_result = []
            for block in response.content:
                
                event={'type':'risk','message':f"calling {block.name} to get customer risk profile"}
                publish(conversation_id,event)
                AgentLog.objects.create(conversation=conversation,event_type='risk',message=f"calling {block.name} to get customer risk profile")
                if block.type == "tool_use":
                    event = {"type": "risk", "message": f"Calling {block.name} to get customer risk profile..."}
                  

                    result = execute_tool(block.name, block.input,conversation_id)

                    tool_result.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": str(result)
                    })
            risk_messages.append({
                "role": "assistant",
                "content": response.content
            })

            risk_messages.append({
                "role": "user",
                "content": tool_result
            })
        else:
            verdict = response.content[0].text
            event={'type':'risk','message':f"Verdict: {verdict[:200]}"}
            publish(conversation_id,event)
            AgentLog.objects.create(conversation=conversation,event_type='risk',message=f"Verdict: {verdict[:200]}")
            publish(conversation_id,DONE)
            return verdict
        





def run_complaint_agent(
    user_message,
    conversation_id,
    order_id,
    user_id
):

    conversation = Conversation.objects.get(
        id=conversation_id,
        user_id=user_id,
        order_id=order_id
    )

    # Load conversation history
    complaint_messages = []

    for msg in conversation.messages.order_by('created_at'):
        complaint_messages.append({
            "role": msg.role,
            "content": msg.content
        })
        
    event = {
        "type": "complaint",
        "message": "Complaint Agent started reviewing the issue"
    }

    publish(conversation_id, event)

    AgentLog.objects.create(
        conversation=conversation,
        event_type="complaint",
        message="Complaint Agent started reviewing the issue"
    )

    while True:

        response = client.messages.create(

            model=antropic_model,

            max_tokens=1024,

            system=COMPLAINT_SYSTEM_PROMPT + f"""

            Context:
            Customer ID: {user_id}
            Order ID: {order_id}
            Conversation ID: {conversation_id}

            You are handling this specific order only.
            """,

            tools=COMPLAINT_TOOLS,

            messages=complaint_messages
        )

        if response.stop_reason == "tool_use":

            tool_results = []

            for block in response.content:

                if block.type == "tool_use":

                    event = {
                        "type": "complaint",
                        "message": "Registering customer complaint"
                    }

                    publish(conversation_id, event)

                    AgentLog.objects.create(
                        conversation=conversation,
                        event_type="complaint",
                        message=f"Calling tool: {block.name}"
                    )

                    result = execute_complaint_tool(
                        block.name,
                        block.input,
                        user_id,
                        conversation_id,
                        order_id
                    )

                    event = {
                        "type": "complaint",
                        "message": f"Complaint tool result: {str(result)[:200]}"
                    }

                    publish(conversation_id, event)

                    AgentLog.objects.create(
                        conversation=conversation,
                        event_type="complaint",
                        message=f"Complaint result: {str(result)[:200]}"
                    )

                    tool_results.append({

                        "type": "tool_result",

                        "tool_use_id": block.id,

                        "content": str(result)

                    })

            complaint_messages.append({

                "role": "assistant",

                "content": response.content

            })

            complaint_messages.append({

                "role": "user",

                "content": tool_results

            })

        else:

            final_reply = response.content[0].text

            event = {
                "type": "complaint",
                "message": final_reply
            }

            publish(conversation_id, event)

            AgentLog.objects.create(
                conversation=conversation,
                event_type="complaint",
                message=final_reply
            )
            publish(conversation_id,DONE)

            return final_reply
