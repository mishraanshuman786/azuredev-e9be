
import os
import base64
from openai import AzureOpenAI

endpoint = os.getenv("ENDPOINT_URL", "https://shipgpt-rag-resource.cognitiveservices.azure.com/")
deployment = os.getenv("DEPLOYMENT_NAME", "gpt-4o-mini")
subscription_key = os.getenv("AZURE_OAI_KEY", "REPLACE_WITH_YOUR_KEY_VALUE_HERE")

# my imports
azure_search_endpoint=os.getenv("AZURE_SEARCH_ENDPOINT")
azure_search_key=os.getenv("AZURE_SEARCH_KEY")
azure_search_index=os.getenv("AZURE_SEARCH_INDEX")

# Initialize Azure OpenAI client with key-based authentication
client = AzureOpenAI(
    azure_endpoint=endpoint,
    api_key=subscription_key,
    api_version="2025-01-01-preview",
)

# IMAGE_PATH = "YOUR_IMAGE_PATH"
# encoded_image = base64.b64encode(open(IMAGE_PATH, 'rb').read()).decode('ascii')

# Prepare the chat prompt
chat_prompt = [
    {
        "role": "system",
        "content": [
            {
                "type": "text",
                "text": "You are an AI assistant that helps people find information."
            }
        ]
    },
    {
        "role": "user",
        "content": [
            {
                "type": "text",
                "text": "I am going to Paris, what should I see?"
            }
        ]
    },
    {
        "role": "assistant",
        "content": [
            {
                "type": "text",
                "text": "Paris, the capital of France, is known for its stunning architecture, art museums, historical landmarks, and romantic atmosphere. Here are some of the top attractions to see in Paris:\n\n1. The Eiffel Tower: The iconic Eiffel Tower is one of the most recognizable landmarks in the world and offers breathtaking views of the city.\n2. The Louvre Museum: The Louvre is one of the world's largest and most famous museums, housing an impressive collection of art and artifacts, including the Mona Lisa.\n3. Notre-Dame Cathedral: This beautiful cathedral is one of the most famous landmarks in Paris and is known for its Gothic architecture and stunning stained glass windows.\n\nThese are just a few of the many attractions that Paris has to offer. With so much to see and do, it's no wonder that Paris is one of the most popular tourist destinations in the world."
            }
        ]
    },
    {
        "role": "user",
        "content": [
            {
                "type": "text",
                "text": "What is so great about #1?"
            }
        ]
    }
]




# # Include speech result if speech is enabled
# messages = chat_prompt

# # Generate the completion
# completion = client.chat.completions.create(
#     model=deployment,
#     messages=messages,
#     max_tokens=800,
#     temperature=0.7,
#     top_p=0.95,
#     frequency_penalty=0,
#     presence_penalty=0,
#     stop=None,
#     stream=False
# )

# print(completion.to_json())

# Get the Prompt
text=input('\nEnter a question:\n')

# configure your data source
extension_config=dict(dataSources=[
    {
        "type":"AzureCognitiveSearch",
        "parameters":{
            "endpoint":azure_search_endpoint,
            "key":azure_search_key,
            "indexName":azure_search_index
        }
    }
])


# Send Request to Azure open ai model
print("...Sending the following request to Azure Open Ai endpoint:")
print("Request: "+ text +"/\n")

response=client.chat.completions.create(
    model=deployment,
    messages=[
        {"role":"system","content":"You are shipgpt Expert"},
        {"role":"user","content":"text"}
    ],
    max_tokens=800,
    temperature=0.5,
    top_p=0.95,
    extra_body=extension_config
)


# Print Response
print("Request: "+ response.choices[0].message.content + "\n")


if(show_citations):
    #Print citation
    print("citations:")
    citations=response.choices[0].message.context["messages"][0]["content"]
    citation_json=json.loads(citations)
    for c in citation_json["citations"]:
        print("  Title "+ c['title'] + "\n  URL: "+ c['url'])


    