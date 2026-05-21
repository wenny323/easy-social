from __future__ import annotations

import pytest

from easy_social.extensions import db
from easy_social.models import PollVote, Post

from conftest import login, logout, register

pytestmark = pytest.mark.integration


def test_create_poll_and_vote_shows_percentages(client, app):
    register(client, "alice")
    response = client.post(
        "/posts/poll",
        data={
            "body": "Favorite season?",
            "option_1": "Spring",
            "option_2": "Summer",
            "option_3": "",
            "option_4": "",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Favorite season?" in response.data

    with app.app_context():
        poll_post = Post.query.filter_by(body="Favorite season?").one()
        assert poll_post.post_kind == "poll"
        assert poll_post.poll is not None
        assert len(poll_post.poll.options) == 2

    logout(client)
    register(client, "bob")
    with app.app_context():
        poll_post = Post.query.filter_by(body="Favorite season?").one()
        option_id = poll_post.poll.options[0].id

    client.post(
        f"/posts/{poll_post.id}/vote",
        data={"option_id": option_id},
        follow_redirects=True,
    )
    explore = client.get("/explore")
    assert b"Spring" in explore.data
    assert b"100" in explore.data or b"100.0" in explore.data


def test_create_poll_rejects_single_option(client, app):
    register(client, "alice")
    response = client.post(
        "/posts/poll",
        data={
            "body": "Only one?",
            "option_1": "Lonely",
            "option_2": "",
            "option_3": "",
            "option_4": "",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"at least" in response.data.lower()
    with app.app_context():
        assert Post.query.filter_by(body="Only one?").first() is None


def test_duplicate_vote_rejected(client, app):
    register(client, "alice")
    client.post(
        "/posts/poll",
        data={
            "body": "Pick one",
            "option_1": "A",
            "option_2": "B",
            "option_3": "",
            "option_4": "",
        },
        follow_redirects=True,
    )
    with app.app_context():
        poll_post = Post.query.filter_by(body="Pick one").one()
        poll_id = poll_post.poll.id
        opt_a = poll_post.poll.options[0].id
        opt_b = poll_post.poll.options[1].id
        post_id = poll_post.id

    client.post(f"/posts/{post_id}/vote", data={"option_id": opt_a}, follow_redirects=True)
    response = client.post(
        f"/posts/{post_id}/vote",
        data={"option_id": opt_b},
        follow_redirects=True,
    )
    assert b"already voted" in response.data.lower()
    with app.app_context():
        assert PollVote.query.filter_by(poll_id=poll_id).count() == 1
