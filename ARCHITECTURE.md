# ERP LLM System Architecture

## Overview

This document describes the architecture of the ERP LLM System, which integrates Large Language Models (LLMs) with Enterprise Resource Planning (ERP) systems to enable natural language querying of business data.

## System Architecture

The system is built on a 6-layer architecture:

```
┌─────────────────────────────────────────┐
│  6. Security & Governance Layer         │
│  (Auth, Logging, Data Masking)          │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│  5. Interface / Application Layer        │
│  (REST API, Web Frontend)               │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│  4. LLM Layer                           │
│  (Query Processing, Prompt Building)     │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│  3. Data Preprocessing / Middleware      │
│  (Transformation, Aggregation, Masking) │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│  2. Data Access Layer                   │
│  (ERP Connectors, Read-Only Access)     │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│  1. ERP System (Data Source)             │
│  (Database, External ERP APIs)           │
└─────────────────────────────────────────┘
```

## Layer 1: ERP System (Data Source)

**Purpose**: Stores and provides access to business data.

**Components**:
- SQLite database (for demo/simulation)
- Support for external ERP systems (SAP, NetSuite, Dynamics 365)
- Data models: Departments, Employees, Products, Orders, Financial Transactions, Inventory Logs

**Key Features**:
- Simulated ERP data for testing
- Ready for integration with real ERP systems
- Comprehensive business entity models

## Layer 2: Data Access Layer

**Purpose**: Provides secure, read-only access to ERP data.

**Components**:
- `erp_connector.py`: Abstract connector interface
- `database.py`: Database session management
- `api_client.py`: REST/OData API clients

**Connector Types**:
1. **LocalDatabaseConnector**: Direct database access (SQLAlchemy)
2. **RESTERPConnector**: REST API integration
3. **DatabaseERPConnector**: SQL database connection
4. **ODataClient**: OData protocol support

**Security Features**:
- Read-only access enforcement
- SQL injection prevention (parameterized queries)
- Connection pooling and session management

## Layer 3: Data Preprocessing / Middleware

**Purpose**: Transforms ERP data into formats suitable for LLM consumption.

**Components**:
- `transformer.py`: Data format conversion (JSON, CSV, Markdown, Summary)
- `aggregator.py`: Data aggregation and summarization
- `data_masker.py`: Sensitive data masking

**Capabilities**:
- Format conversion (JSON, CSV, Markdown, Natural Language)
- Time-based filtering
- Aggregation by fields (sum, average, count)
- Time series generation
- Sensitive data masking (SSN, email, phone, credit cards)

## Layer 4: LLM Layer

**Purpose**: Processes natural language queries and generates intelligent responses.

**Components**:
- `llm_service.py`: LLM API integration (OpenAI, local models)
- `query_processor.py`: Natural language query understanding
- `prompt_builder.py`: Prompt engineering

**Query Processing Flow**:
1. Parse natural language query
2. Extract intent (entity type, filters, time period, aggregation)
3. Build database query or data request
4. Format data for LLM
5. Generate prompt
6. Get LLM response
7. Return formatted answer

**Supported Query Types**:
- Inventory queries ("What's the inventory status?")
- Order queries ("How many orders were delayed?")
- Revenue queries ("Show revenue by department")
- Time-based queries ("Last quarter's sales")
- Top N queries ("Top 5 products")

## Layer 5: Interface / Application Layer

**Purpose**: Provides user-facing interfaces for interacting with the system.

**Components**:
- **REST API** (`app/api/routes/`):
  - `/api/v1/queries`: Natural language query endpoint
  - `/api/v1/data/{entity}`: Direct data access
  - `/api/v1/auth`: Authentication endpoints
- **Web Frontend** (`frontend/`):
  - Interactive query interface
  - Authentication UI
  - Query history display
  - Response visualization

**API Features**:
- RESTful design
- OpenAPI/Swagger documentation
- JWT authentication
- Multiple response formats

## Layer 6: Security & Governance

**Purpose**: Ensures secure access, auditability, and compliance.

**Components**:
- `auth.py`: Authentication and authorization (JWT)
- `logging.py`: Comprehensive audit logging
- `permissions.py`: Role-based access control

**Security Features**:
- JWT-based authentication
- Password hashing (bcrypt)
- Role-based permissions (user, analyst, admin)
- Entity-level access control
- Comprehensive audit logging
- Sensitive data masking
- Read-only data access enforcement

**Audit Logging**:
- All queries logged with:
  - User ID
  - Query text
  - Response
  - Data sources accessed
  - Execution time
  - Success/failure status
  - IP address and user agent

## Data Flow Example

### Natural Language Query Flow

1. **User Input**: "What were the top 5 inventory issues last quarter?"
2. **Query Processing**: Extract intent (entity: products, filter: issues, time: last quarter, limit: 5)
3. **Data Access**: Query inventory logs with filters
4. **Preprocessing**: Aggregate issues, mask sensitive data, format for LLM
5. **LLM Processing**: Generate prompt, get LLM response
6. **Response**: Return formatted answer to user
7. **Audit Log**: Log query, user, execution time, etc.

## Technology Stack

- **Backend**: Python 3.8+, FastAPI
- **Database**: SQLite (demo), SQLAlchemy ORM
- **LLM**: OpenAI API (configurable for other providers)
- **Frontend**: HTML, CSS, JavaScript (vanilla)
- **Security**: JWT, bcrypt, OAuth2
- **Data Processing**: Pandas, NumPy

## Scalability Considerations

1. **Database**: Can be upgraded to PostgreSQL/MySQL for production
2. **Caching**: Redis can be added for query result caching
3. **Load Balancing**: Multiple API instances can be deployed
4. **LLM**: Supports local models (Ollama, Llama.cpp) for cost reduction
5. **Connectors**: Pluggable architecture for different ERP systems

## Security Best Practices

1. **Read-Only Access**: All ERP connectors enforce read-only mode
2. **Data Masking**: Sensitive fields automatically masked
3. **Audit Logging**: All queries logged for compliance
4. **Role-Based Access**: Fine-grained permission control
5. **Input Validation**: All inputs validated and sanitized
6. **SQL Injection Prevention**: Parameterized queries only

## Extension Points

The system is designed for easy extension:

1. **New ERP Connectors**: Implement `ERPConnector` interface
2. **New Query Types**: Add patterns to `QueryProcessor`
3. **New Data Formats**: Extend `DataTransformer`
4. **Custom Permissions**: Add to `Permission` enum
5. **Additional LLM Providers**: Extend `LLMService`

## Deployment

- **Development**: SQLite, single instance
- **Production**: PostgreSQL, multiple instances, load balancer
- **Docker**: Containerization ready
- **Cloud**: Deployable to AWS, Azure, GCP
