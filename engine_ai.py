import ollama

def get_local_response(chat_history, target_model='llama3'):
    """
    Sends structured chat logs containing session context to 
    the locally deployed large language model via Ollama.
    """
    try:
        # Format the persistent state history format for the Ollama API
        formatted_messages = []
        for msg in chat_history:
            formatted_messages.append({
                "role": msg["role"], 
                "content": msg["content"]
            })
            
        response = ollama.chat(
            model=target_model,
            messages=formatted_messages
        )
        return response['message']['content']
    except Exception as e:
        return f"🔴 Local Engine Offline. Please confirm Ollama server status. Details: {str(e)}"