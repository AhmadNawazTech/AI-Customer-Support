from google.genai import types

from order_tools import (
    check_order,
    get_tracking,
    get_shipping_policy,
)


# Function 1: Check order status
check_order_declaration = types.FunctionDeclaration(
    name="check_order",
    description=(
        "Check a customer's order status. "
        "Requires the order number and registered customer email."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "order_id": types.Schema(
                type=types.Type.INTEGER,
                description="Customer's order number."
            ),
            "customer_email": types.Schema(
                type=types.Type.STRING,
                description="Email registered with the order."
            )
        },
        required=["order_id", "customer_email"]
    )
)


# Function 2: Get tracking information
tracking_declaration = types.FunctionDeclaration(
    name="get_tracking",
    description=(
        "Get tracking information for an order. "
        "Requires the order number and registered customer email."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "order_id": types.Schema(
                type=types.Type.INTEGER,
                description="Customer's order number."
            ),
            "customer_email": types.Schema(
                type=types.Type.STRING,
                description="Email registered with the order."
            )
        },
        required=["order_id", "customer_email"]
    )
)


# Function 3: Get shipping policy
shipping_declaration = types.FunctionDeclaration(
    name="get_shipping_policy",
    description=(
        "Get TechStore's delivery time, shipping fees, "
        "and free shipping conditions."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={}
    )
)


# Group functions into one Gemini tool
techstore_tool = types.Tool(
    function_declarations=[
        check_order_declaration,
        tracking_declaration,
        shipping_declaration
    ]
)


# Map Gemini function names to Python functions
AVAILABLE_FUNCTIONS = {
    "check_order": check_order,
    "get_tracking": get_tracking,
    "get_shipping_policy": get_shipping_policy
}


def run_gemini_agent(client, model, user_message, system_instruction):
    """Run Gemini with function calling and execute backend tools."""

    contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_message)]
        )
    ]

    for _ in range(5):
        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(
                tools=[techstore_tool],
                system_instruction=system_instruction
            )
        )

        # Gemini has finished without requesting another function
        if not response.function_calls:
            return response.text

        # Add Gemini's function-call response to conversation history
        contents.append(response.candidates[0].content)

        function_response_parts = []

        # Execute requested backend functions
        for function_call in response.function_calls:
            function_name = function_call.name
            arguments = dict(function_call.args)

            if function_name not in AVAILABLE_FUNCTIONS:
                result = {"error": "Unknown function requested."}
            else:
                print(f"Executing: {function_name}")
                print(f"Arguments: {arguments}")

                result = AVAILABLE_FUNCTIONS[function_name](**arguments)

            function_response_parts.append(
                types.Part.from_function_response(
                    name=function_name,
                    response={"result": result}
                )
            )

        # Send backend results back to Gemini
        contents.append(
            types.Content(
                role="user",
                parts=function_response_parts
            )
        )

    return "I couldn't complete your request. Please contact human support."