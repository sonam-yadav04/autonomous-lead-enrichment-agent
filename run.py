import asyncio
from app.main import run_pipeline

if __name__ == "__main__":
    domains = input("Enter company domains (comma-separated): ")
    domain_list = [
        domain.strip()
        for domain in domains.split(",")
        if domain.strip()
    ]

    asyncio.run(run_pipeline(domain_list))