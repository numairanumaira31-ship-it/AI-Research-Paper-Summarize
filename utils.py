from typing import Any, Callable, Optional, Tuple

from PyPDF2 import PdfReader


def extract_text(pdf: Any) -> str:
    reader = PdfReader(pdf)
    page_text = ((page.extract_text() or "").strip() for page in reader.pages)
    return "\n\n".join(text for text in page_text if text)


def split_text_into_chunks(text: str, tokenizer: Any, max_tokens: int = 450) -> list:
    if max_tokens < 1:
        raise ValueError("max_tokens must be greater than zero")

    token_ids = tokenizer.encode(text, add_special_tokens=False)
    return [
        tokenizer.decode(token_ids[start : start + max_tokens], skip_special_tokens=True)
        for start in range(0, len(token_ids), max_tokens)
    ]


def summarize_document(
    text: str,
    summarizer: Any,
    on_progress: Optional[Callable[[float, str], None]] = None,
) -> str:
    tokenizer = summarizer.tokenizer
    chunks = split_text_into_chunks(text, tokenizer)
    if not chunks:
        raise ValueError("The document contains no text to summarize.")

    def summarize_chunks(parts: list, completed: int, total: int) -> Tuple[list, int]:
        summaries = []
        for part in parts:
            model_input = f"summarize: {part}"
            input_length = len(tokenizer.encode(model_input, add_special_tokens=False))
            max_new_tokens = min(120, max(5, input_length))
            result = summarizer(
                model_input,
                max_new_tokens=max_new_tokens,
                min_length=max(1, min(30, max_new_tokens // 3)),
                do_sample=False,
                truncation=True,
            )
            summaries.append(result[0]["summary_text"].strip())
            completed += 1
            if on_progress:
                on_progress(
                    min(completed / total, 0.99),
                    f"Summarizing section {completed} of {total}...",
                )
        return summaries, completed

    initial_count = len(chunks)
    summaries, completed = summarize_chunks(chunks, 0, initial_count)

    while len(summaries) > 1:
        reduced_chunks = split_text_into_chunks("\n\n".join(summaries), tokenizer)
        if len(reduced_chunks) >= len(summaries):
            break
        summaries, completed = summarize_chunks(
            reduced_chunks, completed, completed + len(reduced_chunks)
        )

    if on_progress:
        on_progress(1.0, "Summary ready.")
    return "\n\n".join(summaries)