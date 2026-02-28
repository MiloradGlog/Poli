"""NL Parser service — converts natural language to StrategyDSL using LangChain."""
import logging
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.language_models import BaseChatModel
from app.config import get_settings
from app.dsl.schema import StrategyDSL

logger = logging.getLogger(__name__)
settings = get_settings()

SYSTEM_PROMPT = """You are a prediction market strategy assistant. Convert the user's natural language strategy description into a structured strategy definition.

You must output a valid strategy with these components:
- name: A short descriptive name
- description: What the strategy does
- market_filter: How to find relevant markets (tags, min_volume_24h, min_liquidity, active, search_query)
- entry_conditions: Conditions to enter a trade. Each has a field (yes_price, no_price, volume_24h, volume_total, liquidity, spread), an operator (lt, lte, gt, gte, eq, neq), and a numeric value. Prices are between 0 and 1 (e.g., 10 cents = 0.10).
- exit_conditions: When to exit. Types: take_profit (exit when price reaches this), stop_loss (exit when price drops to this), trailing_stop (fraction to trail, e.g. 0.1 = 10%), time_limit_hours.
- action: What to trade — side (YES or NO) and amount_usd (dollars per trade)
- risk: max_position_per_market_usd, max_total_exposure_usd, max_markets
- schedule: interval_minutes (how often to check, 1-1440)

Important:
- Prices in prediction markets range from 0.00 to 1.00 (representing probability)
- "10 cents" = 0.10, "90 cents" = 0.90
- Always include at least one entry condition
- Default to conservative risk limits if not specified
- If the user mentions specific markets by name, use search_query in market_filter"""


def get_llm() -> BaseChatModel:
    """Get configured LLM based on provider setting."""
    provider = settings.llm_provider.lower()
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model="gpt-4o-mini",
            api_key=settings.openai_api_key,
            temperature=0,
        )
    elif provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model="claude-sonnet-4-20250514",
            api_key=settings.anthropic_api_key,
            temperature=0,
        )
    elif provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key,
            temperature=0,
        )
    elif provider == "ollama":
        from langchain_community.chat_models import ChatOllama
        return ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=0,
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


async def parse_nl_to_dsl(natural_language: str) -> StrategyDSL:
    """Parse natural language strategy description into StrategyDSL."""
    llm = get_llm()
    structured_llm = llm.with_structured_output(StrategyDSL)

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human", "{input}"),
    ])

    chain = prompt | structured_llm
    result = await chain.ainvoke({"input": natural_language})
    return result
