import argparse
import os
import sys
from pathlib import Path

import httpx

from .agent import AgentError, ResearchAgent
from .llm import ChatClient, LLMError
from .parallel import ParallelClient


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gksa", description="Research a question with Parallel and write a cited Markdown answer."
    )
    parser.add_argument("question", help="research question")
    parser.add_argument("--lang", help="report language, e.g. zh-Hant or en (default: infer)")
    parser.add_argument("--depth", choices=["quick", "overview", "report", "dossier"],
                        help="research depth (default: infer)")
    parser.add_argument("--clarification", help="answer to the agent's one clarification question")
    parser.add_argument("--allow-async", action="store_true",
                        help="allow a deep Task API run (may wait minutes and cost more)")
    parser.add_argument("-o", "--output", type=Path, help="write the report to a Markdown file")
    parser.add_argument("--llm-base-url", default=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
                        help="OpenAI-compatible API root; default: LLM_BASE_URL or OpenAI")
    parser.add_argument("--llm-model", default=os.getenv("LLM_MODEL"),
                        help="provider model ID; default: LLM_MODEL")
    args = parser.parse_args(argv)
    if not args.question.strip():
        parser.error("the research question cannot be empty")
    if args.clarification is not None and not args.clarification.strip():
        parser.error("--clarification cannot be empty")
    if not args.llm_model:
        parser.error("set LLM_MODEL or pass --llm-model")
    llm_key = os.getenv("LLM_API_KEY")
    if not llm_key:
        parser.error("set LLM_API_KEY in the environment")
    parallel_key = os.getenv("PARALLEL_API_KEY")
    if not parallel_key:
        parser.error("set PARALLEL_API_KEY; this CLI has no native web search fallback")

    with httpx.Client() as http:
        parallel = ParallelClient(parallel_key, http)
        llm = None
        try:
            llm = ChatClient(llm_key, args.llm_base_url, args.llm_model, http)
            result = ResearchAgent(llm, parallel).run(
                args.question, language=args.lang, depth=args.depth, clarification=args.clarification,
                allow_async=args.allow_async,
            )
            if result.clarification is not None:
                print(result.clarification)
                print("Rerun with the original question and --clarification YOUR_ANSWER.", file=sys.stderr)
            elif args.output:
                args.output.write_text(result.report + "\n", encoding="utf-8")
            else:
                print(result.report)
        except (AgentError, LLMError, OSError) as exc:
            print(f"gksa: {exc}", file=sys.stderr)
            return 1
        finally:
            print(parallel.costs.summary(), file=sys.stderr)
            if llm is not None:
                print(f"model tokens: {llm.input_tokens:,} in / {llm.output_tokens:,} out", file=sys.stderr)
    return 0
