from decimal import Decimal, InvalidOperation

from rest_framework import status
from rest_framework.permissions import AllowAny, DjangoModelPermissionsOrAnonReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Review, Post
from .services import newest_first


def serialize_thought(thought):
    """
    Convert a Review or Post model object into data that can be
    encoded as JSON.
    """

    data = {
        "id": thought.id,
        "type": thought.kind,
        "title": thought.title,
        "created_at": thought.created_at.isoformat(),
    }

    if thought.kind == "review":
        data["rating"] = float(thought.rating)

    return data


def list_response(thoughts):
    """Wrap a sequence of thoughts in the standard list response."""

    results = [serialize_thought(thought) for thought in thoughts]

    return Response(
        {
            "count": len(results),
            "results": results,
        }
    )


def detail_response(model, pk):
    """Return one thought of the given model, or a 404."""

    try:
        thought = model.objects.get(pk=pk)
    except model.DoesNotExist:
        return Response(
            {"error": "Thought not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response(serialize_thought(thought))


def validate_title_and_body(data):
    """
    Return (title, body, errors) for the fields shared by
    Posts and Reviews.
    """

    title = data.get("title")
    body = data.get("body")

    errors = {}

    if not isinstance(title, str) or not title.strip():
        errors["title"] = "Title is required and must be text."
    elif len(title.strip()) > 200:
        errors["title"] = "Title must be 200 characters or fewer."

    if not isinstance(body, str) or not body.strip():
        errors["body"] = "Body is required and must be text."

    if errors:
        return None, None, errors

    return title.strip(), body.strip(), errors


def validate_rating(rating):
    """
    Return (Decimal rating, None) or (None, error message).
    A rating is 0-10 with at most one decimal place.
    """

    if rating is None:
        return None, "Rating is required."

    if isinstance(rating, bool) or not isinstance(rating, (int, float, str)):
        return None, "Rating must be a number."

    try:
        rating = Decimal(str(rating))
    except InvalidOperation:
        return None, "Rating must be a number."

    if not rating.is_finite():
        return None, "Rating must be a number."

    if rating < 0 or rating > 10:
        return None, "Rating must be between 0 and 10."

    exponent = rating.as_tuple().exponent
    if not isinstance(exponent, int) or exponent < -1:
        return None, "Rating can have at most one decimal place."

    return rating, None


class ThoughtList(APIView):
    """
    GET: return all Thoughts (Reviews and Posts) as JSON, newest first.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        thoughts = newest_first(
            Review.objects.all(),
            Post.objects.all(),
        )

        return list_response(thoughts)


class PostListCreate(APIView):
    """
    GET: return all Posts as JSON, newest first (public).
    POST: create a Post from {"title", "body"}
    (token for a user with thoughts.add_post required).
    """

    permission_classes = [DjangoModelPermissionsOrAnonReadOnly]
    queryset = Post.objects.all()

    def get(self, request):
        posts = Post.objects.order_by("-created_at", "-pk")

        return list_response(posts)

    def post(self, request):
        title, body, errors = validate_title_and_body(request.data)

        if errors:
            return Response(
                {"errors": errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        post = Post.objects.create(
            title=title,
            body=body,
        )

        return Response(
            serialize_thought(post),
            status=status.HTTP_201_CREATED,
        )


class PostDetail(APIView):
    """
    GET: return a single Post as JSON.
    """

    permission_classes = [AllowAny]

    def get(self, request, pk):
        return detail_response(Post, pk)


class ReviewListCreate(APIView):
    """
    GET: return all Reviews as JSON, newest first (public).
    POST: create a Review from {"title", "body", "rating"}
    (token for a user with thoughts.add_review required).
    """

    permission_classes = [DjangoModelPermissionsOrAnonReadOnly]
    queryset = Review.objects.all()

    def get(self, request):
        reviews = Review.objects.order_by("-created_at", "-pk")

        return list_response(reviews)

    def post(self, request):
        title, body, errors = validate_title_and_body(request.data)

        rating, rating_error = validate_rating(request.data.get("rating"))
        if rating_error:
            errors["rating"] = rating_error

        if errors:
            return Response(
                {"errors": errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        review = Review.objects.create(
            title=title,
            body=body,
            rating=rating,
        )

        return Response(
            serialize_thought(review),
            status=status.HTTP_201_CREATED,
        )


class ReviewDetail(APIView):
    """
    GET: return a single Review as JSON.
    """

    permission_classes = [AllowAny]

    def get(self, request, pk):
        return detail_response(Review, pk)
