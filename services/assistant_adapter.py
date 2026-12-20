
def create_agent_runner(agent):

    def run(question, history=None):

        result = agent.ask(
            question,
            history=history
        )

        statistics = result.get(
            "statistics", {}
        )

        normalized_trace = []

        for call in result.get("tool_trace", []):

            normalized_call = dict(call)

            normalized_call["name"] = (
                    call.get("name")
                    or call.get("tool")
                    or "Unknown tool"
            )

            normalized_trace.append(
                normalized_call
            )

        metrics = dict(statistics)

        return {
            "status": result["status"],
            "answer": result["answer"],
            "model": result.get("model"),
            "tool_trace": normalized_trace,
            "metrics": metrics,
        }

    return run
