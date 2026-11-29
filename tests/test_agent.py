import json
import unittest

import httpx

from gksa.agent import AgentError, ResearchAgent, _contains_url
from gksa.llm import ChatClient, LLMError
from gksa.parallel import ParallelClient


SOURCE = "https://example.org/charter"
UNREAD = "https://example.net/unread"
PLAN = {
    "contract": {
        "purpose": "study", "question": "When did the UN Charter enter into force?",
        "language": "zh-Hant", "depth": "report", "time_sensitivity": "historical",
        "evidence_standard": "primary", "viewpoint_balance": "not contested",
        "deliverable": "Markdown", "assumptions": "Focus on the entry into force.",
        "study_type": "general", "series_finale": False,
    },
    "subquestions": ["When was it signed?", "When did it enter into force?"],
    "query_plan": [
        {"language": "en", "queries": ["UN charter entry into force"]},
        {"language": "zh-Hant", "queries": ["聯合國憲章 生效 日期"]},
    ],
}


def assistant(text):
    return {"role": "assistant", "content": text}


def tool_call(name, **args):
    return {"role": "assistant", "content": None, "tool_calls": [{
        "id": f"call_{name}", "type": "function",
        "function": {"name": name, "arguments": json.dumps(args)},
    }]}


class AgentTest(unittest.TestCase):
    def setup_agent(self, turns, parallel_handler):
        self.llm_requests = []
        self.parallel_requests = []
        turns = iter(turns)

        def handler(request):
            if request.url.host == "llm.example":
                self.assertEqual(request.url.path, "/v1/chat/completions")
                self.assertEqual(request.headers["authorization"], "Bearer llm-key")
                self.assertNotIn("x-api-key", request.headers)
                self.llm_requests.append(json.loads(request.content))
                turn = next(turns)
                if isinstance(turn, httpx.Response):
                    return turn
                return httpx.Response(200, json={"choices": [{"message": turn}]})
            self.assertEqual(request.url.host, "api.parallel.ai")
            self.assertNotIn("llm-key", str(request.headers))
            self.parallel_requests.append(request.url.path)
            return parallel_handler(request)

        http = httpx.Client(transport=httpx.MockTransport(handler))
        self.addCleanup(http.close)
        parallel = ParallelClient("parallel-key", http)
        return ResearchAgent(ChatClient("llm-key", "https://llm.example/v1/", "test-model", http), parallel)

    def test_remote_plain_http_endpoint_is_rejected(self):
        http = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200)))
        self.addCleanup(http.close)
        with self.assertRaisesRegex(LLMError, "must use HTTPS"):
            ChatClient("llm-key", "http://llm.example/v1", "test-model", http)
        ChatClient("llm-key", "http://127.0.0.1:8000/v1", "test-model", http)
        ChatClient("llm-key", "http://localhost:8000/v1", "test-model", http)

    def test_plans_then_falls_back_and_repairs_unfetched_citation(self):
        def parallel(request):
            if request.url.path == "/v1/responses":
                return httpx.Response(503)
            if request.url.path == "/v1/search":
                self.assertEqual(json.loads(request.content)["search_queries"],
                                 ["UN charter entry into force", "聯合國憲章 生效 日期"])
                return httpx.Response(200, json={"results": [{"url": SOURCE}, {"url": UNREAD}]})
            self.assertEqual(request.url.path, "/v1/extract")
            return httpx.Response(200, json={
                "results": [{"url": SOURCE, "title": "UN Charter", "publish_date": "2001-01-01",
                             "acquired_at": "2026-11-29T00:00:00Z", "excerpts": ["24 October 1945"]},
                            {"url": UNREAD, "excerpts": []}],
                "errors": [{"url": UNREAD, "error_type": "fetch_error"}],
            })

        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("web_research", question="When did the Charter take effect?", reasoning_effort="medium"),
            tool_call("web_search", objective="primary source", search_queries=[
                "UN charter entry into force", "聯合國憲章 生效 日期",
            ]),
            tool_call("web_fetch", objective="verify the exact date", urls=[SOURCE, UNREAD]),
            assistant("憲章於 1945 年 10 月 24 日生效。[S2]"),
            assistant("憲章於 1945 年 10 月 24 日生效。[S1]"),
        ], parallel)
        result = agent.run("聯合國憲章何時生效？", language="zh-Hant", depth="report")
        self.assertEqual(result.report, f"憲章於 1945 年 10 月 24 日生效。[S1](<{SOURCE}>)")
        self.assertEqual(self.parallel_requests, ["/v1/responses", "/v1/search", "/v1/extract"])
        planning, researching = self.llm_requests[:2]
        self.assertNotIn("tools", planning)
        self.assertIn("Gemini-style analytical scaffold", planning["messages"][0]["content"])
        self.assertNotIn("# Bible-study patterns", researching["messages"][0]["content"])
        self.assertEqual(json.loads(planning["messages"][1]["content"])["output_language"], "zh-Hant")
        self.assertEqual(json.loads(researching["messages"][1]["content"])["research_plan"], PLAN)
        self.assertEqual([message["role"] for message in researching["messages"]], ["system", "user"])
        self.assertEqual({tool["function"]["name"] for tool in researching["tools"]},
                         {"web_search", "web_fetch", "web_research"})
        self.assertIn("HTTP 503", self.llm_requests[2]["messages"][-1]["content"])
        evidence = json.loads(self.llm_requests[4]["messages"][-1]["content"])
        self.assertEqual([source["source_id"] for source in evidence["sources"]], ["S1"])
        self.assertEqual(evidence["sources"][0]["publish_date"], "2001-01-01")
        self.assertEqual(evidence["sources"][0]["acquired_at"], "2026-11-29T00:00:00Z")
        self.assertIn("unknown source ID", self.llm_requests[5]["messages"][-1]["content"])

    def test_clarification_before_spending(self):
        agent = self.setup_agent([assistant('{"clarification":"Which charter do you mean?"}')],
                                 lambda _: self.fail("No web calls before clarification"))
        result = agent.run("When was the charter adopted?")
        self.assertIsNone(result.report)
        self.assertEqual(result.clarification, "Which charter do you mean?")
        self.assertEqual(self.parallel_requests, [])

    def test_supplied_clarification_does_not_allow_second_question(self):
        agent = self.setup_agent([
            assistant('{"clarification":"Which year?"}'), assistant(json.dumps(PLAN)),
            tool_call("web_fetch", objective="verify", urls=[SOURCE]),
            assistant("憲章於 1945 年 10 月 24 日生效。[S1]"),
        ], lambda _: httpx.Response(200, json={"results": [{"url": SOURCE, "excerpts": ["24 October 1945"]}]}))
        result = agent.run("When did the charter enter into force?", clarification="The United Nations Charter.")
        self.assertIsNone(result.clarification)
        self.assertIn("[S1]", result.report)

    def test_reasoning_details_survive_tool_call_round_trip(self):
        reasoning = [{"type": "reasoning.text", "text": "use the primary source"}]
        call = tool_call("web_fetch", objective="verify", urls=[SOURCE])
        call["reasoning_details"] = reasoning
        agent = self.setup_agent([
            assistant(json.dumps(PLAN)), call,
            assistant("憲章於 1945 年 10 月 24 日生效。[S1]"),
        ], lambda _: httpx.Response(200, json={"results": [{"url": SOURCE, "excerpts": ["24 October 1945"]}]}))
        result = agent.run("When did the charter enter into force?")
        self.assertIn("[S1]", result.report)
        follow_up_messages = self.llm_requests[2]["messages"]
        tool_assistant = next(message for message in follow_up_messages if message.get("tool_calls"))
        self.assertEqual(tool_assistant["reasoning_details"], reasoning)

    def test_null_clarification_does_not_short_circuit_research(self):
        agent = self.setup_agent([
            assistant(json.dumps({**PLAN, "clarification": None})),
            tool_call("web_fetch", objective="verify", urls=[SOURCE]),
            assistant("憲章於 1945 年 10 月 24 日生效。[S1]"),
        ], lambda _: httpx.Response(200, json={"results": [{"url": SOURCE, "excerpts": ["24 October 1945"]}]}))
        result = agent.run("When did the charter enter into force?")
        self.assertIsNone(result.clarification)
        self.assertIn("[S1]", result.report)

    def test_supplied_clarification_removes_stray_plan_question(self):
        agent = self.setup_agent([
            assistant(json.dumps({**PLAN, "clarification": "Which year?"})),
            tool_call("web_fetch", objective="verify", urls=[SOURCE]),
            assistant("憲章於 1945 年 10 月 24 日生效。[S1]"),
        ], lambda _: httpx.Response(200, json={"results": [{"url": SOURCE, "excerpts": ["24 October 1945"]}]}))
        result = agent.run("When did the charter enter into force?", clarification="The United Nations Charter.")
        self.assertIsNone(result.clarification)
        self.assertIn("[S1]", result.report)

    def test_no_fetched_evidence_requires_explicit_gap_report(self):
        def parallel(request):
            self.assertEqual(request.url.path, "/v1/extract")
            return httpx.Response(200, json={
                "results": [],
                "errors": [{"url": SOURCE, "error_type": "fetch_error"}],
            })

        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("web_fetch", objective="verify", urls=[SOURCE]),
            assistant("憲章於 1945 年 10 月 24 日生效。"),
        ], parallel)
        result = agent.run("When did the charter enter into force?")
        self.assertEqual(result.report, "無法讀取任何來源，因此不能提供事實結論。")

    def test_no_evidence_marker_cannot_release_unsupported_facts(self):
        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("web_fetch", objective="verify", urls=[SOURCE]),
            assistant("[NO_FETCHED_EVIDENCE] The charter was signed in 1800."),
        ], lambda _: httpx.Response(200, json={"results": []}))
        result = agent.run("When was the charter signed?", language="en")
        self.assertEqual(result.report, "No sources could be read, so no factual conclusions can be provided.")

    def test_no_evidence_notice_is_translated_to_selected_language(self):
        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("web_fetch", objective="verify", urls=[SOURCE]),
            assistant("Unsupported factual answer."),
            assistant('{"notice":"Aucune source n’a pu être lue, aucune conclusion factuelle ne peut être fournie."}'),
        ], lambda _: httpx.Response(200, json={
            "results": [], "errors": [{"url": SOURCE, "error_type": "fetch_error"}],
        }))
        result = agent.run("When did the charter enter into force?", language="fr")
        self.assertEqual(
            result.report,
            "Aucune source n’a pu être lue, aucune conclusion factuelle ne peut être fournie.",
        )
        translation_request = self.llm_requests[-1]
        self.assertEqual(json.loads(translation_request["messages"][1]["content"])["target_language"], "fr")

    def test_invalid_unicode_translation_falls_back_to_english_notice(self):
        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("web_fetch", objective="verify", urls=[SOURCE]),
            assistant("Unsupported factual answer."),
            assistant(json.dumps({"notice": "Aucune source \ud800"})),
        ], lambda _: httpx.Response(200, json={
            "results": [], "errors": [{"url": SOURCE, "error_type": "fetch_error"}],
        }))
        result = agent.run("When did the charter enter into force?", language="fr")
        self.assertEqual(result.report, "No sources could be read, so no factual conclusions can be provided.")

    def test_sourceless_research_output_does_not_force_an_impossible_fetch(self):
        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("web_research", question="When did the charter enter into force?", reasoning_effort="low"),
            assistant("Unsupported factual answer."),
        ], lambda _: httpx.Response(200, json={
            "status": "completed",
            "output": [{"type": "message", "content": [{"text": "No source URL was returned; the answer only discussed https:// syntax."}]}],
        }))
        result = agent.run("When did the charter enter into force?", language="en")
        self.assertEqual(result.report, "No sources could be read, so no factual conclusions can be provided.")

    def test_invalid_deep_research_call_does_not_consume_async_budget(self):
        def parallel(request):
            if request.method == "POST":
                self.assertEqual(request.url.path, "/v1/tasks/runs")
                return httpx.Response(200, json={"run_id": "run-1", "status": "running"})
            self.assertEqual(request.url.path, "/v1/tasks/runs/run-1/result")
            return httpx.Response(200, json={
                "run": {"status": "completed"}, "output": "Prose without links.",
            })

        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("deep_research"),
            tool_call("deep_research", question="When did the charter enter into force?"),
            assistant("Unsupported factual answer."),
        ], parallel)
        result = agent.run("When did the charter enter into force?", language="en", allow_async=True)
        self.assertEqual(result.report, "No sources could be read, so no factual conclusions can be provided.")
        self.assertEqual(self.parallel_requests, ["/v1/tasks/runs", "/v1/tasks/runs/run-1/result"])

    def test_leads_left_unfetched_are_an_error_not_a_no_evidence_report(self):
        def parallel(request):
            self.assertEqual(request.url.path, "/v1/search")
            return httpx.Response(200, json={"results": [{"url": SOURCE}]})

        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("web_search", objective="find sources", search_queries=["UN charter"]),
            assistant("The charter entered into force in 1800."),
            assistant("The charter entered into force in 1800."),
        ], parallel)
        with self.assertRaisesRegex(AgentError, "fetch relevant sources"):
            agent.run("When did the charter enter into force?", language="en")

    def test_tool_limit_with_failed_fetches_returns_evidence_limitation(self):
        def parallel(request):
            self.assertEqual(request.url.path, "/v1/extract")
            return httpx.Response(200, json={
                "results": [], "errors": [{"url": SOURCE, "error_type": "fetch_error"}],
            })

        agent = self.setup_agent(
            [assistant(json.dumps(PLAN))]
            + [tool_call("web_fetch", objective="verify", urls=[SOURCE]) for _ in range(12)],
            parallel,
        )
        result = agent.run("When did the charter enter into force?", language="en")
        self.assertEqual(result.report, "No sources could be read, so no factual conclusions can be provided.")
        self.assertEqual(len(self.parallel_requests), 12)

    def test_invalid_unicode_source_url_is_not_citable_evidence(self):
        def parallel(_):
            payload = {"results": [{"url": "https://example.org/\ud800", "excerpts": ["some text"]}]}
            return httpx.Response(200, content=json.dumps(payload).encode("ascii"))

        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("web_fetch", objective="verify", urls=[SOURCE]),
            assistant("The charter entered into force in 1945. [S1]"),
        ], parallel)
        result = agent.run("When did the charter enter into force?", language="en")
        self.assertEqual(result.report, "No sources could be read, so no factual conclusions can be provided.")

    def test_url_lead_detection_accepts_ipv6_and_rejects_bare_schemes(self):
        self.assertTrue(_contains_url("See https://[2001:db8::1]/path for evidence."))
        self.assertFalse(_contains_url("The text only explains that URLs begin with https:// here."))
        self.assertFalse(_contains_url("A bracketed mention [https://example.org] is not itself a lead."))

    def test_malformed_extract_entries_do_not_crash_research(self):
        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("web_fetch", objective="verify", urls=[SOURCE]),
            assistant("Unsupported factual answer."),
        ], lambda _: httpx.Response(200, json={
            "results": [None, {"url": SOURCE, "excerpts": [None, 1]}, {"url": SOURCE, "full_content": 1}],
        }))
        result = agent.run("When did the charter enter into force?", language="en")
        self.assertEqual(result.report, "No sources could be read, so no factual conclusions can be provided.")

    def test_invalid_unicode_report_is_retried_before_output(self):
        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("web_fetch", objective="verify", urls=[SOURCE]),
            httpx.Response(200, content=json.dumps({"choices": [{"message": assistant(
                "The charter entered into force in 1945. [S1] \ud800"
            )}]}).encode("ascii")),
            assistant("The charter entered into force in 1945. [S1]"),
        ], lambda _: httpx.Response(200, json={
            "results": [{"url": SOURCE, "excerpts": ["entered into force in 1945"]}],
        }))
        result = agent.run("When did the charter enter into force?", language="en")
        self.assertIn("1945. [S1](<https://example.org/charter>)", result.report)
        result.report.encode("utf-8")

    def test_a_model_cannot_bypass_citation_check_with_raw_markdown_link(self):
        agent = self.setup_agent([
            assistant(json.dumps(PLAN)),
            tool_call("web_fetch", objective="verify", urls=[SOURCE]),
            assistant(f"Unsupported [reference]({UNREAD}). [S1]"),
            assistant(f"Still unsupported <{UNREAD}>. [S1]"),
        ], lambda _: httpx.Response(200, json={"results": [{"url": SOURCE, "excerpts": ["some text"]}]}))
        with self.assertRaisesRegex(AgentError, "outside the fetched-source IDs"):
            agent.run("Question", allow_async=True)
        self.assertIn("deep_research", [tool["function"]["name"] for tool in self.llm_requests[1]["tools"]])

    def test_bible_study_contract_loads_only_matching_template_and_finale_overlay(self):
        templates = {
            "bible_book": "# Book-study template",
            "bible_passage": "# Chapter and passage-study template",
            "bible_controversy": "# Biblical scholarship controversy template",
        }
        examples = [
            ("為何有學者把但以理書的成書日期定在主前二世紀？", "bible_controversy", False),
            ("查考哈該書並連結以斯拉記和尼希米記；這是系列最後一堂。", "bible_book", True),
            ("收集馬可福音第五章的資料，參考英文和中文來源。", "bible_passage", False),
            ("尼希米記13章：回顧被擄歸回系列，提供教導和應用。", "bible_passage", True),
        ]
        for question, study_type, series_finale in examples:
            with self.subTest(study_type=study_type, series_finale=series_finale):
                contract = {**PLAN["contract"], "study_type": study_type,
                            "series_finale": series_finale, "question": question}
                draft = {**PLAN, "contract": contract}
                revised = {
                    **draft,
                    "query_plan": [*draft["query_plan"],
                                   {"language": "en", "queries": ["target text named edition"]}],
                }
                agent = self.setup_agent([
                    assistant(json.dumps(draft)),
                    assistant(json.dumps(revised)),
                    tool_call("web_fetch", objective="read the target passage", urls=[SOURCE]),
                    assistant("經文分析。[S1]"),
                ], lambda _: httpx.Response(200, json={
                    "results": [{"url": SOURCE, "excerpts": ["Bible text"]}],
                }))
                agent.run(question)
                planning, replanning, researching = self.llm_requests[:3]
                self.assertIn("bible_controversy", planning["messages"][0]["content"])
                self.assertIn("not merely because the chapter is the last one", planning["messages"][0]["content"])
                self.assertEqual(json.loads(replanning["messages"][1]["content"])["draft_research_plan"], draft)
                self.assertEqual(json.loads(researching["messages"][1]["content"])["research_plan"], revised)
                planning_guidance = replanning["messages"][0]["content"]
                self.assertIn("# Bible-study patterns", planning_guidance)
                guidance = researching["messages"][0]["content"]
                self.assertIn("# Bible-study patterns", guidance)
                self.assertEqual("# Series-finale overlay" in guidance, series_finale)
                self.assertEqual("# Series-finale overlay" in planning_guidance, series_finale)
                for kind, heading in templates.items():
                    self.assertEqual(heading in planning_guidance, kind == study_type)
                    self.assertEqual(heading in guidance, kind == study_type)

    def test_bible_revision_cannot_change_study_route(self):
        contract = {**PLAN["contract"], "study_type": "bible_book", "series_finale": False}
        draft = {**PLAN, "contract": contract}
        changed = {**draft, "contract": {**contract, "study_type": "bible_passage",
                                         "series_finale": True}}
        agent = self.setup_agent([
            assistant(json.dumps(draft)),
            assistant(json.dumps(changed)),
            tool_call("web_fetch", objective="read the target passage", urls=[SOURCE]),
            assistant("經文分析。[S1]"),
        ], lambda _: httpx.Response(200, json={"results": [{"url": SOURCE, "excerpts": ["Bible text"]}]}))
        agent.run("查考哈該書。")
        researching = self.llm_requests[2]
        self.assertEqual(json.loads(researching["messages"][1]["content"])["research_plan"], draft)
        guidance = researching["messages"][0]["content"]
        self.assertIn("# Book-study template", guidance)
        self.assertNotIn("# Chapter and passage-study template", guidance)
        self.assertNotIn("# Series-finale overlay", guidance)

    def test_invalid_bible_revision_falls_back_to_valid_draft(self):
        contract = {**PLAN["contract"], "study_type": "bible_book", "series_finale": False}
        draft = {**PLAN, "contract": contract}
        invalid = {**draft, "contract": {**contract, "study_type": "../private"}}
        agent = self.setup_agent([
            assistant(json.dumps(draft)),
            assistant("not json"),
            assistant(json.dumps(invalid)),
            tool_call("web_fetch", objective="read the target passage", urls=[SOURCE]),
            assistant("經文分析。[S1]"),
        ], lambda _: httpx.Response(200, json={"results": [{"url": SOURCE, "excerpts": ["Bible text"]}]}))
        result = agent.run("查考哈該書。")
        self.assertIn("[S1]", result.report)
        researching = self.llm_requests[3]
        self.assertEqual(json.loads(researching["messages"][1]["content"])["research_plan"], draft)

    def test_bible_revision_provider_error_falls_back_to_valid_draft(self):
        contract = {**PLAN["contract"], "study_type": "bible_book", "series_finale": False}
        draft = {**PLAN, "contract": contract}
        agent = self.setup_agent([
            assistant(json.dumps(draft)),
            httpx.Response(503),
            tool_call("web_fetch", objective="read the target passage", urls=[SOURCE]),
            assistant("經文分析。[S1]"),
        ], lambda _: httpx.Response(200, json={"results": [{"url": SOURCE, "excerpts": ["Bible text"]}]}))
        result = agent.run("查考哈該書。")
        self.assertIn("[S1]", result.report)
        self.assertEqual(self.parallel_requests, ["/v1/extract"])
        researching = self.llm_requests[2]
        self.assertEqual(json.loads(researching["messages"][1]["content"])["research_plan"], draft)

    def test_invalid_study_route_retries_before_researching(self):
        invalid = {**PLAN, "contract": {**PLAN["contract"], "study_type": "../private"}}
        agent = self.setup_agent([
            assistant(json.dumps(invalid)), assistant(json.dumps(invalid)),
        ], lambda _: self.fail("Invalid plans must not start research"))
        with self.assertRaisesRegex(AgentError, "incomplete research plan"):
            agent.run("Question")
        self.assertEqual(len(self.llm_requests), 2)
