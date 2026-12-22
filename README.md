
## Quick Start

### Prerequisites

- Git
- Docker Engine
- Docker Compose
- Python 3.10+
- Node.js and npm

### 1. Clone the repository

git clone https://github.com/NaveenkumarGnanasekar/Meridian.git
cd Meridian

### 2. Configure environment variables

cp .env.example .env

Edit .env and configure your local database password,
JWT secret and optional LLM API key.

### 3. Start PostgreSQL and Redis

docker compose up -d db redis

### 4. Initialise the database schema

make db-init

### 5. Generate synthetic data

python3 -m venv .venv
source .venv/bin/activate
pip install numpy pandas

make gen-data

### 6. Load synthetic data

make load-data

### 7. Start the backend

docker compose up -d --build backend

### 8. Start the frontend

cd frontend
npm install
npm run dev

### 9. Run backend tests

cd backend
pytest -q

### API documentation

http://localhost:8000/docs

### Important

- Never commit your .env file.
- Use synthetic data during development.
- Each developer maintains their own local database.
- Never store real NBFC customer information in the public repository.    
