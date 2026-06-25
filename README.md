# Stretch Thu — Multi-Service Coordinator (Honors Track)

> Honors Track — for learners who have completed all core Module 10 assignments, are On Track or Advanced, and are attending consistently.

This project decomposes the Module 10 Lab monolithic backend into multiple independent microservices and introduces a coordinator that orchestrates requests between them. A classifier service determines which downstream services should answer a question, while the coordinator fans out requests concurrently, aggregates responses, and gracefully handles partial failures.

> Read the full specification:
> https://LevelUp-Applied-AI.github.io/aispire-14005-pages/modules/module-10/14bc816e

---

# Architecture

The application consists of five FastAPI microservices:

* **Coordinator** – Entry point for clients. Calls the classifier, routes requests, aggregates responses, and handles partial failures.
* **Classifier Service** – Determines which downstream service(s) should answer a question.
* **NLP Service** – Handles entity extraction requests.
* **Knowledge Graph Service (KG)** – Handles graph-related queries.
* **RAG Service** – Handles retrieval-augmented generation responses.

```
                    Client
                      │
                      ▼
              Coordinator (/answer)
                      │
               POST /classify
                      ▼
               Classifier Service
                      │
      ┌───────────────┼────────────────┐
      ▼               ▼                ▼
  NLP Service     KG Service      RAG Service
```

---

# Running the Project

Build and start all services:

```bash
docker compose up --build
```

Stop the stack:

```bash
docker compose down
```

---

# Service Endpoints

| Service     | Endpoint           |
| ----------- | ------------------ |
| Coordinator | POST `/answer`     |
| Classifier  | POST `/classify`   |
| NLP         | POST `/extract`    |
| KG          | POST `/kg/query`   |
| RAG         | POST `/rag/answer` |

Each service also exposes:

```
GET /healthz
```

for Docker health checks.

---

# End-to-End Demo

## 1. Start the services

```bash
docker compose up --build
```

Verify all containers are healthy:

```bash
docker compose ps
```

---

## 2. Send a request

Example:

```bash
curl -X POST http://localhost:8000/answer \
-H "Content-Type: application/json" \
-d "{\"question\":\"Summarize this document and extract organizations.\"}"
```

---

## 3. Expected response

```json
{
  "results": {
    "nlp_svc": {
      "entities": []
    },
    "rag_svc": {
      "answer": "..."
    }
  },
  "partial": false,
  "responded": [
    "nlp_svc",
    "rag_svc"
  ]
}
```

---

# Partial Failure Demo

Stop the RAG service:

```bash
docker compose stop rag_svc
```

Send the same request again.

Expected response:

```json
{
  "results": {
    "nlp_svc": {
      "entities": []
    },
    "rag_svc": null
  },
  "partial": true,
  "responded": [
    "nlp_svc"
  ]
}
```

Restart the service:

```bash
docker compose start rag_svc
```

---

# Structured Coordinator Logging

Each inbound request is logged with:

* Requested question
* Selected downstream services
* Successfully responding services
* Total request latency

Example log:

```text
INFO request question="Summarize this document" called=["nlp_svc","rag_svc"] responded=["nlp_svc","rag_svc"] latency_ms=124.63
```

Example partial-failure log:

```text
INFO request question="Summarize this document" called=["nlp_svc","rag_svc"] responded=["nlp_svc"] latency_ms=5124.17 partial=true
```

This structured logging format is used for observability and will be consumed in Module 11.

---

# Project Structure

```
.
├── coordinator/
├── services/
│   ├── classifier_svc/
│   ├── kg_svc/
│   ├── nlp_svc/
│   └── rag_svc/
├── tests/
├── docker-compose.yml
└── README.md
```

---

# Submission

Submit:

* GitHub Pull Request URL
* Successful CI workflow
* Docker Compose health status
* Partial-failure demonstration output

Paste the Pull Request URL into **TalentLMS → Module 10 → Stretch Thu**.

---

# License

This repository is provided for educational use only.

See the [LICENSE](LICENSE) file for licensing terms.
