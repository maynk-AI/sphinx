
import httpx

from app.core.github import create_github_app_token
from urllib.parse import quote
import base64

async def get_github_installation(installation_id: int) -> dict:
    app_token = create_github_app_token()

    url = (
        f"https://api.github.com/app/installations/"
        f"{installation_id}"
    )

    headers = {
        "Authorization": f"Bearer {app_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(
            url,
            headers=headers,
            timeout=15.0,
        )

        response.raise_for_status()

        return response.json()

async def get_user_account_installation(github_account_id: str) -> dict | None:
    app_token = create_github_app_token()
    headers = {
        "Authorization": f"Bearer {app_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    url = "https://api.github.com/app/installations"
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0)) as client:
        page = 1
        while True:
            response = await client.get(
                url,
                headers=headers,
                params={"per_page": 100, "page": page},
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()
            installations = response.json()
            for installation in installations:
                account = installation.get("account") or {}
                if (
                    account.get("type") == "User"
                    and str(account.get("id")) == github_account_id
                ):
                    return installation
            if len(installations) < 100:
                return None
            page += 1

async def create_installation_token(installation_id: int) -> dict:
    app_token = create_github_app_token()

    url = (
        f"https://api.github.com/app/installations/"
        f"{installation_id}/access_tokens"
    )

    headers = {
        "Authorization": f"Bearer {app_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(
            url,
            headers=headers,
            json={
                "permissions": {
                    "contents": "read",
                    "metadata": "read",
                }
            },
            timeout=15.0,
        )

        response.raise_for_status()

        return response.json()

async def get_installation_repositories(installation_id: int) -> list:
    installation_token = await create_installation_token(
        installation_id
    )

    access_token = installation_token["token"]

    url = "https://api.github.com/installation/repositories"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    repositories = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0)) as client:
        page = 1
        while True:
            response = await client.get(
                url,
                headers=headers,
                params={"per_page": 100, "page": page},
            )
            response.raise_for_status()
            current_page = response.json().get("repositories", [])
            repositories.extend(current_page)
            if len(current_page) < 100:
                return repositories
            page += 1


async def get_installation_repository(
    installation_id: int,
    owner: str,
    repo: str,
) -> tuple[dict, str]:
    installation_token = await create_installation_token(installation_id)
    access_token = installation_token["token"]
    url = f"https://api.github.com/repos/{quote(owner, safe='')}/{quote(repo, safe='')}"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0)) as client:
        response = await client.get(url, headers=headers)
        response.raise_for_status()
        return response.json(), access_token

async def get_repository_tree(
    installation_id:int,
    owner:str,
    repo:str,
    branch:str,
    access_token:str | None = None,
    ) -> dict:
    if access_token is None:
        installation_token = await create_installation_token(
            installation_id
        )
        access_token = installation_token["token"]

    encoded_branch = quote(branch,safe="")

    url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repo}/git/trees/{encoded_branch}"
    )

    headers = {
        "Authorization":f"Bearer {access_token}",
        "Accept":"application/vnd.github+json",
        "X-GitHub-Api-Version":"2022-11-28"
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(
            url,
            headers=headers,
            params={"recursive":"1"},
            timeout=30.0
        )
    response.raise_for_status()

    return response.json()

async def get_repository_file_content(
    installation_id:int,
    owner:str,
    repo:str,
    file_path:str,
    branch:str,
    access_token:str | None = None,
    client: httpx.AsyncClient | None = None,
    expected_sha: str | None = None,
    )-> str:

    if access_token is None:
        installation_token = await create_installation_token(installation_id)
        access_token = installation_token["token"]

    encoded_path = quote(file_path,safe="/")

    url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repo}/contents/{encoded_path}"
    )

    headers = {
        "Authorization":f"Bearer {access_token}",
        "Accept":"application/vnd.github+json",
        "X-GitHub-Api-Version":"2022-11-28"
    }

    if client is None:
        async with httpx.AsyncClient() as new_client:
            response = await new_client.get(
                url,
                headers=headers,
                params={"ref": branch},
                timeout=30.0,
            )
    else:
        response = await client.get(
            url,
            headers=headers,
            params={"ref": branch},
            timeout=30.0,
        )

    response.raise_for_status()

    data = response.json()

    if expected_sha is not None and data.get("sha") != expected_sha:
        raise RuntimeError("Repository branch changed during synchronization")

    if data.get("encoding") != "base64":
        raise ValueError("Unsupported file encoding")

    content = base64.b64decode(data["content"]).decode("utf-8")

    return content
