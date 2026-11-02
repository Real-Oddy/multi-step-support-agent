# Multi-Step Order Support Agent

> A Python-based AI agent that investigates e-commerce order inquiries using structured tool calling, relational order records, simulated logistics events, and retrieval-augmented policy information. The system produces validated responses and can create support escalation tickets when required.
>
> Built with PydanticAI, SQLite, ChromaDB, Streamlit, and Docker. Demonstrated using synthetic order and logistics data.

## Demo

Run the Streamlit interface locally:

```bash
python -m streamlit run app.py
```

Open [http://localhost:8504](http://localhost:8504). The app includes sample prompts in its sidebar. There is no hosted demo URL configured in this repository.

The command-line interface is also available:

```bash
python main.py
```

Try questions such as:

- `Where is my order ORD-1003?` — looks up the shipped order and its simulated tracking events.
- `Why is ORD-1004 delayed?` — looks up the delayed shipment and can create an escalation ticket.
- `What is the return policy for ORD-1005?` — looks up the order category and retrieves the related policy.

The agent returns a validated response with an order number, current status, explanation, recommended action, and escalation flag.

## Architecture

```mermaid
flowchart LR
    Customer --> UI["Streamlit UI or CLI"]
    UI --> Agent["PydanticAI agent"]
    Agent <--> Model["Anthropic Claude"]
    Agent --> Tools["Async tools"]
    Tools --> DB["SQLite: orders and tickets"]
    Tools --> Tracking["Simulated logistics API"]
    Tools --> Retriever["Return-policy retrieval"]
    Retriever --> Chroma["ChromaDB"]
    Retriever --> Embeddings["OpenAI embeddings"]
    Agent --> Response["Validated AgentResponse"]
    Response --> UI
```

At startup, the app validates that the required API key variables are present, initializes SQLite, and prepares the ChromaDB policy collection. When a customer asks about an order, the agent uses tools to look up order details, inspect simulated shipment events, retrieve policy text, or create a support ticket.

## Setup

### Requirements

- Python 3.12
- OpenAI API key for policy embeddings
- Anthropic API key for the agent model
- Docker and Docker Compose are optional for containerized use

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/Real-Oddy/multi-step-support-agent.git
cd multi-step-support-agent
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Create a `.env` file in the repository root and provide your own keys:

```dotenv
OPENAI_API_KEY=your_openai_api_key
ANTHROPIC_API_KEY=your_anthropic_api_key
```

The `.env` file is ignored by Git. Keep real credentials out of source files and commits. Startup validation checks that both values are non-empty; the provider verifies whether the credentials are valid when a request is made.

To run in Docker, create the same `.env` file and start the service:

```bash
docker compose up --build
```

The container serves Streamlit on port `8504`. Docker Compose persists the SQLite database, ChromaDB files, and logs in named volumes.

## Example execution

For the delayed sample order, enter:

```text
Why is ORD-1004 delayed?
```

The agent looks up `ORD-1004`, checks its waybill against the simulated tracking service, applies the more-than-three-days delay rule, and creates a support ticket when escalation is required. The UI displays the structured response and indicates whether a ticket was raised.

The other seeded scenarios include a processing order with pending payment (`ORD-1001`), a processing order that has already been paid (`ORD-1002`), an on-time shipment (`ORD-1003`), and a delivered order (`ORD-1005`). Sample dates are refreshed at application startup to keep the scenarios current.

## Testing evidence

Install the application and test dependencies, then run the suite:

```bash
python -m pip install -r requirements.txt -r requirements-test.txt
python -m pytest -v tests/
```

The tests cover API key validation, startup orchestration, response models, SQLite orders and tickets, simulated tracking and delay logic, agent tool traces, tool formatting, and RAG initialization and retrieval. Provider calls are mocked in tests; fake key values are used where configuration is tested, so test runs do not need real API credentials.

GitHub Actions runs this command on pushes and pull requests. Its Docker build job depends on the test job and runs only after tests pass. Check the repository’s latest Actions run for the current pass/fail result.

## Engineering limitations

- Order records, shipment events, and policy content are synthetic examples; there is no connection to a real commerce database or carrier.
- The agent can evaluate cancellation eligibility and explain the policy, but the project does not include a tool that changes an order’s cancellation status.
- Escalation tickets are stored in the local SQLite database. The project does not connect them to an external support platform.
- The policy collection uses local ChromaDB persistence and OpenAI embeddings. The agent uses Anthropic, so running the application requires both provider credentials.
- Startup checks that keys are present, not that they are valid. Provider errors can still occur during embedding or inference.
- Authentication, authorization, rate limiting, and production-scale database operations are outside this demo’s scope.
