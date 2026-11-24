import re
from decimal import Decimal

from langchain_core.documents import Document
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser

from src.core.constants import CONNECTION, MODEL_COST_PER_MILLION_TOKENS
from src.core.log import get_logger
from src.core.prompts import CONTEXTUALIZE_PROMPT, QA_PROMPT

logger = get_logger(__name__)

MAX_HISTORY_MESSAGES = 6
MAX_HISTORY_MESSAGE_CHARS = 4000
MAX_HISTORY_TOTAL_CHARS = 12000


def build_chat_history_messages(history: list | None) -> list[BaseMessage]:
    """Convert request-provided chat history into LangChain messages.

    Keeps only the most recent messages and caps per-message/total size to
    avoid global in-memory state and bound prompt growth across workers.
    """
    if not history:
        return []

    trimmed_items = list(history)[-MAX_HISTORY_MESSAGES:]
    normalized: list[tuple[str, str]] = []
    for item in trimmed_items:
        role = getattr(item, "role", None) or (
            item.get("role") if isinstance(item, dict) else None
        )
        content = getattr(item, "content", None) or (
            item.get("content") if isinstance(item, dict) else None
        )
        if not content or role not in {"user", "assistant"}:
            continue
        text = str(content).strip()
        if not text:
            continue
        if len(text) > MAX_HISTORY_MESSAGE_CHARS:
            text = text[:MAX_HISTORY_MESSAGE_CHARS]
        normalized.append((role, text))

    # Enforce total size cap by dropping oldest retained messages first.
    total_chars = sum(len(text) for _, text in normalized)
    while normalized and total_chars > MAX_HISTORY_TOTAL_CHARS:
        _, dropped = normalized.pop(0)
        total_chars -= len(dropped)

    messages: list[BaseMessage] = []
    for role, content in normalized:
        if role == "user":
            messages.append(HumanMessage(content=content))
        else:
            messages.append(AIMessage(content=content))
    return messages


def get_contextualize_rag_chain():
    """Chain to rewrite a follow-up question into a standalone question."""
    logger.info("invoked contextualize rag")
    from src.factory import get_provider_factory

    chain = (
        CONTEXTUALIZE_PROMPT | get_provider_factory().create_llm() | StrOutputParser()
    )
    return chain


def contextualize_question(question: str, chat_history: list[BaseMessage]) -> str:
    if chat_history:
        reformulated_question = get_contextualize_rag_chain().invoke(
            {"chat_history": chat_history, "question": question}
        )
        logger.info("Reformulated question: %s", reformulated_question)
        return reformulated_question
    logger.info("non reformulated question: %s", question)
    return question


def format_docs(docs: Document) -> str:
    """
    Parses retrieved documents into a structured string for LLM consumption.

    This function iterates through a list of LangChain Document objects,
    extracting both the page content and the source title from the metadata.
    By explicitly labeling the 'METADATA_TITLE', it helps the LLM distinguish
    between the actual book title and other titles mentioned within the text body.

    Args:
        docs (list[langchain_core.documents.Document]): A list of Document objects
            returned by a vector store similarity search.

    Returns:
        str: A single formatted string containing numbered documents with
            explicit metadata and content sections, separated by double newlines.
    """
    formatted_chunks = []
    for i, doc in enumerate(docs, start=1):
        doc_title = doc.metadata.get("title", "Unknown Title")
        doc_content = doc.page_content

        formatted_chunk = (
            f"--- DOCUMENT {i} ---\n"
            f"--- Metadata Title: {doc_title} ---\n"
            f"--- Document Content: {doc_content} ---\n"
        )
        formatted_chunks.append(formatted_chunk)

    return "\n\n".join(formatted_chunks)


def retrieve_documents(
    question: str, user_id: int, book_id: int, chat_history: list[BaseMessage]
) -> list[Document]:
    """Retrieve relevant documents scoped to a specific user and book."""
    from src.factory import get_provider_factory

    reformulated_question = contextualize_question(question, chat_history)
    docs = (
        get_provider_factory()
        .create_vector_store(connection=CONNECTION)
        .similarity_search(
            query=reformulated_question,
            k=10,
            filter={"user_id": user_id, "book_id": book_id},
        )
    )
    pretty_print_documents(docs=docs)
    return docs


def contextualized_retrival(input_dict) -> list[Document]:
    """Backward-compatible retrieval helper.

    Supports legacy input with user_id only, and new input with book_id.
    """
    chat_history = input_dict.get("chat_history", [])
    question = input_dict["question"]
    user_id = input_dict.get("user_id")
    book_id = input_dict.get("book_id")
    if book_id is None:
        # Legacy behavior fallback (user-scoped). Kept for compatibility with older tests.
        from src.factory import get_provider_factory

        reformulated_question = contextualize_question(question, chat_history)
        docs = (
            get_provider_factory()
            .create_vector_store(connection=CONNECTION)
            .similarity_search(
                query=reformulated_question, k=10, filter={"user_id": user_id}
            )
        )
        pretty_print_documents(docs=docs)
        return docs
    return retrieve_documents(
        question=question, user_id=user_id, book_id=book_id, chat_history=chat_history
    )


def pretty_print_documents(docs: list[Document]) -> None:
    for i, doc in enumerate(docs, 1):
        logger.info("DOC: %s: %s", i, clean_llm_output(doc.page_content))


def extract_sources_from_documents(docs: list[Document]) -> list[dict]:
    """Extract source/page metadata from retrieved documents."""
    sources = []
    seen = set()
    for doc in docs:
        metadata = doc.metadata or {}
        page = metadata.get("page")
        if isinstance(page, int):
            page = page + 1  # PyMuPDF pages are typically 0-indexed
        source = {
            "page": page if isinstance(page, int) else None,
            "source": metadata.get("source") or metadata.get("title"),
            "book_id": metadata.get("book_id"),
        }
        key = (source.get("page"), source.get("source"), source.get("book_id"))
        if key in seen:
            continue
        seen.add(key)
        sources.append(source)
    return sources


def generate_book_chat_response(
    query: str, user_id: int, book_id: int, chat_history: list[BaseMessage]
) -> tuple[str, dict | None, list[dict]]:
    """Run per-book RAG chat and return answer, usage metadata, and sources."""
    from src.factory import get_provider_factory

    docs = retrieve_documents(
        question=query, user_id=user_id, book_id=book_id, chat_history=chat_history
    )
    context = format_docs(docs)
    llm = get_provider_factory().create_llm()
    result = (QA_PROMPT | llm).invoke(
        {
            "context": context,
            "question": query,
            "chat_history": chat_history,
        }
    )
    answer = clean_llm_output(getattr(result, "content", str(result)))
    usage_metadata = getattr(result, "usage_metadata", None)
    sources = extract_sources_from_documents(docs)
    return answer, usage_metadata, sources


def clean_llm_output(text: str) -> str:
    """Removes Markdown bold markers and cleans up all extraneous whitespace
    and special characters."""
    cleaned_text = re.sub(r"\*\*", "", text)
    cleaned_text = re.sub(r"\s+", " ", cleaned_text).strip()
    cleaned_text = cleaned_text.replace("*", "").replace("_", "").replace("\\", "")

    return cleaned_text


def calculate_token_cost(token_usage: dict, model_name: str) -> str:
    """Calculates the total monetary cost incurred for a given prompt-response pair based on token usage.

    The cost is calculated by summing the input token cost and the output token cost
    using the predefined cost rates for the specified model.

    Args:
        token_usage: A dictionary containing the token counts, expected to have keys "input_tokens" and "output_tokens".
        model_name: name of llm model (eg: gpt-4o-mini, gpt-5, etc..)

    Returns:
        A string representation of the total calculated cost (e.g., "0.00015").
    """
    input_tokens = token_usage.get("input_tokens", 0)
    output_tokens = token_usage.get("output_tokens", 0)
    return str(
        Decimal(
            get_input_token_cost(input_tokens=input_tokens, model_name=model_name)
            + get_output_token_cost(output_tokens=output_tokens, model_name=model_name)
        )
    )


def get_output_token_cost(output_tokens: int, model_name) -> float:
    """Calculates the monetary cost specifically for the output (response) tokens.

    The cost is based on the model's defined cost per million output tokens.

    Args:
        output_tokens: The number of tokens generated in the LLM's response.
        model_name: name of llm model (eg: gpt-4o-mini, gpt-5, etc..)

    Returns:
        The total cost of the output tokens as a float.
    """
    output_token_cost = output_tokens * (
        MODEL_COST_PER_MILLION_TOKENS[model_name]["o"] / 1_000_000
    )
    return output_token_cost


def get_input_token_cost(input_tokens: int, model_name: str) -> float:
    """Calculates the monetary cost specifically for the input (prompt/context) tokens.

    The cost is based on the model's defined cost per million input tokens.

    Args:
        input_tokens: The number of tokens sent to the LLM in the prompt and context.
        model_name: name of llm model (eg: gpt-4o-mini, gpt-5, etc..)

    Returns:
        The total cost of the input tokens as a float.
    """
    input_token_cost = input_tokens * (
        MODEL_COST_PER_MILLION_TOKENS[model_name]["i"] / 1_000_000
    )
    return input_token_cost
