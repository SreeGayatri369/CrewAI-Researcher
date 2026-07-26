import os
from pathlib import Path

from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent


def load_env_file():
    project_root = Path(__file__).resolve().parents[2]
    env_path = project_root / ".env"

    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env_file()


def patch_crewai_groq_cache_breakpoint():
    try:
        import crewai.llms.cache as crewai_cache
        crewai_cache.mark_cache_breakpoint = lambda msg: msg
    except Exception:
        pass

    try:
        import crewai.experimental.agent_executor as experimental_agent_executor
        experimental_agent_executor.mark_cache_breakpoint = lambda msg: msg
    except Exception:
        pass

    try:
        import crewai.agents.crew_agent_executor as crew_agent_executor
        crew_agent_executor.mark_cache_breakpoint = lambda msg: msg
    except Exception:
        pass

    try:
        import litellm

        original_completion = litellm.completion

        def strip_cache_breakpoint(value):
            if isinstance(value, dict):
                return {
                    key: strip_cache_breakpoint(item)
                    for key, item in value.items()
                    if key != "cache_breakpoint"
                }

            if isinstance(value, list):
                return [strip_cache_breakpoint(item) for item in value]

            return value

        def patched_completion(*args, **kwargs):
            if "messages" in kwargs:
                kwargs["messages"] = strip_cache_breakpoint(kwargs["messages"])
            return original_completion(*args, **kwargs)

        litellm.completion = patched_completion

    except Exception:
        pass


patch_crewai_groq_cache_breakpoint()


def get_llm():
    model = os.getenv("MODEL", "groq/openai/gpt-oss-120b")
    groq_api_key = os.getenv("GROQ_API_KEY")

    if not groq_api_key:
        raise ValueError("GROQ_API_KEY is missing. Please add it to your .env file.")

    return LLM(
        model=model,
        api_key=groq_api_key,
        temperature=0.3
    )


@CrewBase
class Researcher():
    """Researcher crew"""

    agents: list[BaseAgent]
    tasks: list[Task]

    @agent
    def researcher(self) -> Agent:
        return Agent(
            config=self.agents_config["researcher"],
            llm=get_llm(),
            verbose=True
        )

    @agent
    def reporting_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["reporting_analyst"],
            llm=get_llm(),
            verbose=True
        )

    @task
    def research_task(self) -> Task:
        return Task(
            config=self.tasks_config["research_task"],
        )

    @task
    def reporting_task(self) -> Task:
        return Task(
            config=self.tasks_config["reporting_task"],
            output_file="report.md"
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
            tracing=True
        )
