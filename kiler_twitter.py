import os
from typing import Optional, List

import tweepy
from bs4 import BeautifulSoup
from requests import get, RequestException
from dotenv import load_dotenv


def get_movie_message(url: str) -> Optional[str]:
    """Scrape movie information from a Teleman page and return a formatted message if airing today."""
    try:
        response = get(url, timeout=10)
        response.raise_for_status()
    except RequestException as e:
        print(f"[Error] Failed to fetch {url}: {e}")
        return None

    soup = BeautifulSoup(response.content, 'html.parser')
    title = soup.find('h1', class_='title', itemprop='name')
    title_text = title.get_text(strip=True) if title else "Film"

    schedule_section = soup.find('div', id='show-sched')
    if not schedule_section:
        return None

    table = schedule_section.find('table')
    if not table:
        return None

    rows = table.find('tbody').find_all('tr', recursive=False)
    showtimes = []

    for row in rows:
        cells = row.find_all('td')
        if len(cells) < 3:
            continue

        date_label = cells[0].find('div')
        time_span = cells[1].find('span')
        channel_link = cells[2].find('a')

        if not (date_label and time_span and channel_link):
            continue

        if date_label.get_text(strip=True) == "dziś":
            time = time_span.get_text(strip=True)
            channel = channel_link.get_text(strip=True)
            showtimes.append(f"{channel}, godz. {time}")

    if not showtimes:
        return None

    if len(showtimes) == 1:
        return f"{title_text}: {showtimes[0]}."
    else:
        joined = "; ".join(showtimes)
        return f"{title_text}: {joined}."


def authenticate_client() -> tweepy.Client:
    """Authenticate and return a Tweepy client."""
    api_key = os.getenv('API_KEY')
    api_key_secret = os.getenv('API_KEY_SECRET')
    access_token = os.getenv('ACCESS_TOKEN')
    access_token_secret = os.getenv('ACCESS_TOKEN_SECRET')

    if not all([api_key, api_key_secret, access_token, access_token_secret]):
        raise EnvironmentError("Twitter API credentials are missing in the environment variables.")

    return tweepy.Client(
        consumer_key=api_key,
        consumer_secret=api_key_secret,
        access_token=access_token,
        access_token_secret=access_token_secret
    )


def post_tweet(status: str) -> None:
    """Post a tweet with the given status text."""
    client = authenticate_client()
    client.create_tweet(text=status)
    print(f"[Tweet Sent]")


def collect_movie_messages(urls: List[str]) -> List[str]:
    """Fetch messages for all movies and filter valid ones."""
    messages = [get_movie_message(url) for url in urls]
    return [msg for msg in messages if msg]


def main():
    load_dotenv()

    urls = [
        'https://www.teleman.pl/tv/Kiler-708394',
        'https://www.teleman.pl/tv/Kilerow-2-Och-717021'
    ]

    movie_messages = collect_movie_messages(urls)

    if movie_messages:
        status = "Tak.\n\n" + "\n".join(movie_messages)
    else:
        status = "Nie."

    post_tweet(status)
    #print(status)

if __name__ == "__main__":
    main()
