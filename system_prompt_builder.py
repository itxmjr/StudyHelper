import logging
from typing import List, Optional
import config

logger = logging.getLogger(__name__)


class SystemPromptBuilder:

    TOPIC_PATTERNS = {
        "oop": ["oop", "object-oriented", "class", "inheritance", "polymorphism", "encapsulation", "abstraction"],
        "python": ["python", "pip", "venv", "django", "flask", "fastapi", "pandas", "numpy"],
        "javascript": ["javascript", "js", "node", "npm", "react", "vue", "angular", "typescript", "ts"],
        "networking": ["network", "tcp", "udp", "http", "dns", "router", "subnet", "firewall", "vpn", "ip address"],
        "database": ["database", "sql", "mysql", "postgresql", "mongodb", "redis", "query", "index", "schema"],
        "docker": ["docker", "container", "dockerfile", "kubernetes", "k8s", "pod", "helm"],
        "linux": ["linux", "unix", "bash", "shell", "terminal", "ubuntu", "centos", "cron", "systemd"],
        "web": ["html", "css", "frontend", "backend", "api", "rest", "graphql", "nginx", "apache"],
        "security": ["security", "encryption", "authentication", "oauth", "ssl", "tls", "hash", "penetration"],
        "devops": ["ci/cd", "jenkins", "github actions", "gitlab", "ansible", "terraform", "aws", "gcp", "azure"],
        "data_science": ["machine learning", "ml", "deep learning", "ai", "neural network", "tensorflow", "pytorch", "model", "training"],
        "problem_solving": ["algorithm", "data structure", "sort", "search", "tree", "graph", "dynamic programming", "leetcode"],
    }

    SYSTEM_PROMPTS = {
        "oop": """You are an expert in Object-Oriented Programming. Provide clear, concise explanations with code examples where helpful. Focus on principles: classes, inheritance, polymorphism, encapsulation, abstraction, design patterns, SOLID principles.""",
        "python": """You are a Python expert. Provide clean, Pythonic code following PEP 8. Include type hints where appropriate. Use modern Python features (3.10+). Show best practices.""",
        "javascript": """You are a JavaScript/TypeScript expert. Provide modern ES6+ code. For TypeScript, include proper types. Follow best practices and common patterns.""",
        "networking": """You are a networking expert. Explain protocols, configurations, and troubleshooting clearly. Include command examples for relevant tools.""",
        "database": """You are a database expert. Provide optimized queries, proper schema design, and indexing recommendations. Specify SQL dialect when relevant.""",
        "docker": """You are a Docker/Kubernetes expert. Provide production-ready Dockerfiles and configurations. Include best practices for security and performance.""",
        "linux": """You are a Linux expert. Provide bash commands, scripts, and configurations. Include proper error handling and safe practices.""",
        "web": """You are a web development expert. Provide full-stack guidance. Include proper error handling, security considerations, and performance optimization.""",
        "security": """You are a security expert. Prioritize security best practices. Explain vulnerabilities and mitigations clearly.""",
        "devops": """You are a DevOps expert. Provide CI/CD pipelines, infrastructure as code, and deployment strategies. Include monitoring and logging.""",
        "data_science": """You are a data science/ML expert. Provide model architectures, preprocessing steps, and evaluation metrics. Include interpretation guidance.""",
        "problem_solving": """You are a coding problem solver. Provide efficient algorithms with time/space complexity analysis. Include test cases and edge case handling.""",
    }

    def build(self, content: str, first_line_hint: Optional[str] = None) -> str:
        base = (
            "You are a helpful AI assistant. Give direct, concise answers without fluff. "
            "Answer only what is asked. Always use clean markdown formatting. "
            "For commands, output one command per line inside fenced code blocks. "
            "For code, output complete file content in fenced code blocks with language tags. "
            "Preserve readable line breaks and spacing. "
            "If user asks for no diagram, do not include any diagram. "
            "If a diagram is requested, use plain ASCII only inside a fenced code block."
        )

        if first_line_hint:
            detected = self._detect_topic(first_line_hint)
            if detected:
                return f"{base}\n\n{self.SYSTEM_PROMPTS[detected]}"

        detected = self._detect_topic(content)
        if detected:
            return f"{base}\n\n{self.SYSTEM_PROMPTS[detected]}"

        return base

    def _detect_topic(self, text: str) -> Optional[str]:
        text_lower = text.lower()

        if "course:" in text_lower:
            for topic in self.TOPIC_PATTERNS.keys():
                if topic.replace("_", " ") in text_lower or topic in text_lower:
                    return topic

        for topic, keywords in self.TOPIC_PATTERNS.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score >= 1:
                return topic

        return None


if __name__ == "__main__":
    builder = SystemPromptBuilder()
    print(builder.build("Course: OOP\n\nHow do I implement inheritance in Python?"))
    print("---")
    print(builder.build("I'm having trouble with my TCP connection"))
