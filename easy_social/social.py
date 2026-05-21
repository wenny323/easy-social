from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import desc, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from .extensions import db
from .media import save_media
from .models import Comment, Poll, PollOption, PollVote, Post, User, followers
from .poll import option_stats, parse_poll_option_labels

bp = Blueprint("social", __name__)


def _post_query():
    poll_load = joinedload(Post.poll).joinedload(Poll.options)
    return Post.query.options(
        joinedload(Post.author),
        joinedload(Post.repost_of).joinedload(Post.author),
        poll_load,
        joinedload(Post.repost_of).joinedload(Post.poll).joinedload(Poll.options),
    )


def _comment_counts_for_posts(posts: list[Post]) -> dict[int, int]:
    post_ids = {post.display_post.id for post in posts}
    if not post_ids:
        return {}

    counts = dict.fromkeys(post_ids, 0)
    rows = (
        db.session.query(Comment.post_id, func.count(Comment.id))
        .filter(Comment.post_id.in_(post_ids))
        .group_by(Comment.post_id)
        .all()
    )
    counts.update({post_id: count for post_id, count in rows})
    return counts


def _poll_vote_counts(poll_ids: list[int]) -> dict[int, dict[int, int]]:
    if not poll_ids:
        return {}

    rows = (
        db.session.query(PollVote.poll_id, PollVote.option_id, func.count(PollVote.id))
        .filter(PollVote.poll_id.in_(poll_ids))
        .group_by(PollVote.poll_id, PollVote.option_id)
        .all()
    )
    result: dict[int, dict[int, int]] = {poll_id: {} for poll_id in poll_ids}
    for poll_id, option_id, count in rows:
        result[poll_id][option_id] = count
    return result


def _user_votes_for_polls(poll_ids: list[int]) -> dict[int, int]:
    if not poll_ids:
        return {}

    rows = (
        db.session.query(PollVote.poll_id, PollVote.option_id)
        .filter(
            PollVote.poll_id.in_(poll_ids),
            PollVote.user_id == current_user.id,
        )
        .all()
    )
    return {poll_id: option_id for poll_id, option_id in rows}


def _poll_context_for_posts(posts: list[Post]) -> tuple[dict[int, list], dict[int, int]]:
    poll_by_post_id: dict[int, Poll] = {}
    for post in posts:
        content = post.display_post
        if content.is_poll and content.poll:
            poll_by_post_id[content.id] = content.poll

    poll_ids = [poll.id for poll in poll_by_post_id.values()]
    vote_counts_by_poll = _poll_vote_counts(poll_ids)
    user_votes = _user_votes_for_polls(poll_ids)

    poll_stats: dict[int, list] = {}
    for post_id, poll in poll_by_post_id.items():
        poll_stats[post_id] = option_stats(
            poll.options,
            vote_counts_by_poll.get(poll.id, {}),
        )

    user_voted_option: dict[int, int] = {}
    for post_id, poll in poll_by_post_id.items():
        if poll.id in user_votes:
            user_voted_option[post_id] = user_votes[poll.id]

    return poll_stats, user_voted_option


def _render_posts_page(template: str, posts: list[Post], **context):
    poll_stats, user_voted_option = _poll_context_for_posts(posts)
    return render_template(
        template,
        posts=posts,
        comment_counts=_comment_counts_for_posts(posts),
        poll_stats=poll_stats,
        user_voted_option=user_voted_option,
        **context,
    )


def _followed_user_ids(users: list[User]) -> set[int]:
    user_ids = [user.id for user in users]
    if not user_ids:
        return set()

    return {
        followed_id
        for (followed_id,) in db.session.query(followers.c.followed_id)
        .filter(
            followers.c.follower_id == current_user.id,
            followers.c.followed_id.in_(user_ids),
        )
        .all()
    }


@bp.route("/")
@login_required
def feed():
    followed_ids = db.session.query(followers.c.followed_id).filter(
        followers.c.follower_id == current_user.id
    )
    posts = (
        _post_query()
        .filter(or_(Post.author_id == current_user.id, Post.author_id.in_(followed_ids)))
        .order_by(desc(Post.created_at))
        .limit(100)
        .all()
    )
    return _render_posts_page("social/feed.html", posts)


@bp.route("/explore")
@login_required
def explore():
    posts = _post_query().order_by(desc(Post.created_at)).limit(100).all()
    users = User.query.filter(User.id != current_user.id).order_by(User.username).limit(50).all()
    return _render_posts_page(
        "social/explore.html",
        posts,
        users=users,
        followed_user_ids=_followed_user_ids(users),
    )


@bp.post("/posts")
@login_required
def create_post():
    body = request.form.get("body", "").strip()

    try:
        media_filename, media_type = save_media(request.files.get("media"))
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(request.referrer or url_for("social.feed"))

    if not body and not media_filename:
        flash("Add text, an image, or a video before posting.", "error")
        return redirect(request.referrer or url_for("social.feed"))

    post = Post(
        body=body,
        media_filename=media_filename,
        media_type=media_type,
        author=current_user,
    )
    db.session.add(post)
    db.session.commit()
    return redirect(url_for("social.feed"))


@bp.post("/posts/poll")
@login_required
def create_poll_post():
    body = request.form.get("body", "").strip()
    raw_options = [
        request.form.get("option_1", ""),
        request.form.get("option_2", ""),
        request.form.get("option_3", ""),
        request.form.get("option_4", ""),
    ]
    labels, error = parse_poll_option_labels(raw_options)
    if error:
        flash(error, "error")
        return redirect(request.referrer or url_for("social.feed"))

    if not body:
        flash("Add a poll question before posting.", "error")
        return redirect(request.referrer or url_for("social.feed"))

    if request.files.get("media") and request.files.get("media").filename:
        flash("Poll posts cannot include image or video attachments.", "error")
        return redirect(request.referrer or url_for("social.feed"))

    post = Post(body=body, post_kind="poll", author=current_user)
    poll = Poll(post=post)
    for position, label in enumerate(labels):
        poll.options.append(PollOption(label=label, position=position))
    db.session.add(post)
    db.session.commit()
    return redirect(url_for("social.feed"))


@bp.post("/posts/<int:post_id>/vote")
@login_required
def vote_on_poll(post_id: int):
    post = db.get_or_404(Post, post_id)
    content = post.display_post
    if not content.is_poll or content.poll is None:
        flash("This post is not a poll.", "error")
        return redirect(request.referrer or url_for("social.feed"))

    option_id = request.form.get("option_id", type=int)
    if not option_id:
        flash("Choose a poll option before voting.", "error")
        return redirect(request.referrer or url_for("social.feed"))

    option = PollOption.query.filter_by(id=option_id, poll_id=content.poll.id).first()
    if option is None:
        flash("Invalid poll option.", "error")
        return redirect(request.referrer or url_for("social.feed"))

    existing = PollVote.query.filter_by(
        poll_id=content.poll.id,
        user_id=current_user.id,
    ).first()
    if existing:
        flash("You already voted on this poll.", "error")
        return redirect(request.referrer or url_for("social.feed"))

    db.session.add(
        PollVote(poll=content.poll, option=option, user=current_user)
    )
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("You already voted on this poll.", "error")

    return redirect(request.referrer or url_for("social.feed"))


@bp.get("/posts/<int:post_id>")
@login_required
def post_detail(post_id: int):
    post = _post_query().filter(Post.id == post_id).first_or_404()
    comments = post.comments.order_by(Comment.created_at.asc()).all()
    poll_stats, user_voted_option = _poll_context_for_posts([post])
    return render_template(
        "social/post_detail.html",
        post=post,
        comments=comments,
        comment_counts={post.display_post.id: len(comments)},
        poll_stats=poll_stats,
        user_voted_option=user_voted_option,
    )


@bp.post("/posts/<int:post_id>/comments")
@login_required
def add_comment(post_id: int):
    post = db.get_or_404(Post, post_id)
    body = request.form.get("body", "").strip()
    if not body:
        flash("Comment cannot be empty.", "error")
    else:
        db.session.add(Comment(body=body, author=current_user, post=post))
        db.session.commit()
    return redirect(url_for("social.post_detail", post_id=post.id))


@bp.post("/posts/<int:post_id>/repost")
@login_required
def repost(post_id: int):
    original = db.get_or_404(Post, post_id).display_post
    if original.author_id == current_user.id:
        flash("You cannot repost your own post.", "error")
        return redirect(request.referrer or url_for("social.feed"))

    existing = Post.query.filter_by(author_id=current_user.id, repost_of_id=original.id).first()
    if existing:
        flash("You already reposted this.", "error")
        return redirect(request.referrer or url_for("social.feed"))

    db.session.add(Post(author=current_user, repost_of=original))
    db.session.commit()
    return redirect(request.referrer or url_for("social.feed"))


@bp.route("/users/<username>")
@login_required
def profile(username: str):
    user = User.query.filter_by(username=username).first_or_404()
    posts = (
        _post_query()
        .filter(Post.author_id == user.id)
        .order_by(desc(Post.created_at))
        .all()
    )
    return _render_posts_page(
        "social/profile.html",
        posts,
        profile_user=user,
    )


@bp.post("/users/<username>/follow")
@login_required
def follow(username: str):
    user = User.query.filter_by(username=username).first_or_404()
    current_user.follow(user)
    db.session.commit()
    return redirect(request.referrer or url_for("social.profile", username=user.username))


@bp.post("/users/<username>/unfollow")
@login_required
def unfollow(username: str):
    user = User.query.filter_by(username=username).first_or_404()
    current_user.unfollow(user)
    db.session.commit()
    return redirect(request.referrer or url_for("social.profile", username=user.username))
