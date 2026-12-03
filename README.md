# Smart Ticket Assignment Agent

An agentic workflow that assigns IT tickets to available, skilled engineers and reacts when availability changes. Built for the Kyndryl "Show the cool: Agentic Workflows" U.S. Hackathon.

Team: Prerana Tiwari, Aryan Verma, Rahul Choudhary

## How it works
1. Classify the ticket (Azure OpenAI GPT-4o, with a keyword fallback)
2. Score engineers on skill fit (60%) and remaining capacity (40%)
3. Assign the best eligible engineer
4. Monitor acknowledgement (30-minute window) and engineer availability
5. Reassign automatically, or escalate to the duty manager if nobody is eligible
6. Explain every decision in a log with a scoring breakdown

## Run it
pip install -r requirements.txt
Create a .env file with AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_KEY and AZURE_OPENAI_DEPLOYMENT
streamlit run app.py

Without Azure credentials the app still runs, using the keyword fallback classifier.

The demo uses synthetic engineer and ticket data. ITSM and workforce-status integrations are future connectors.
