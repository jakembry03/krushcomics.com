from django.urls import path
from . import api

urlpatterns = [
    path(
        "thoughts/",
        api.ThoughtList.as_view(),
        name="api_thought_list",
    ),

    path(
        "thoughts/posts/",
        api.PostListCreate.as_view(),
        name="api_post_list",
    ),

    path(
        "thoughts/posts/<int:pk>/",
        api.PostDetail.as_view(),
        name="api_post_detail",
    ),

    path(
        "thoughts/reviews/",
        api.ReviewListCreate.as_view(),
        name="api_review_list",
    ),

    path(
        "thoughts/reviews/<int:pk>/",
        api.ReviewDetail.as_view(),
        name="api_review_detail",
    ),
]
