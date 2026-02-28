"""Shared test configuration."""
import os

# Use in-memory SQLite for tests
os.environ["DATABASE_URL"] = "sqlite:///test.db"
os.environ["LLM_PROVIDER"] = "openai"
os.environ["OPENAI_API_KEY"] = "test-key"
