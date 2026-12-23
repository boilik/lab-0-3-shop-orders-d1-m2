from django.db.models import Q
from rest_framework import generics, serializers
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from store.models import Book, Author, Genre, Publisher
from .accounts import IsManager


class Pages(PageNumberPagination):
    page_size = 8


class Edition(serializers.ModelSerializer):
    author_names = serializers.SlugRelatedField(source="authors", many=True, read_only=True, slug_field="name")
    genre_name = serializers.CharField(source="genre.name", read_only=True)
    publisher_name = serializers.CharField(source="publisher.name", read_only=True)
    picture = serializers.SerializerMethodField()
    year = serializers.IntegerField(min_value=1, max_value=9999)

    class Meta:
        model = Book
        fields = ["id", "title", "authors", "author_names", "genre", "genre_name",
                  "publisher", "publisher_name", "year", "age", "stock", "description",
                  "price", "image", "picture"]
        extra_kwargs = {"authors": {"allow_empty": False}, "image": {"write_only": True}}

    def get_picture(self, book):
        return book.image.url if book.image else ("/static/" + book.cover if book.cover else None)


class Options(generics.GenericAPIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "authors": Author.objects.values("id", "name"),
            "genres": Genre.objects.values("id", "name"),
            "publishers": Publisher.objects.values("id", "name"),
        })


class Filters(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True, max_length=160)
    genre = serializers.IntegerField(required=False, min_value=1)
    age = serializers.IntegerField(required=False, min_value=0)
    author = serializers.IntegerField(required=False, min_value=1)
    year = serializers.IntegerField(required=False, min_value=1)
    sort = serializers.ChoiceField(choices=["title", "price", "-price"], default="title")


class Catalog(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = Edition
    pagination_class = Pages

    def get_queryset(self):
        filters = Filters(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        args = filters.validated_data
        query = args.pop("q", "").casefold()
        sort = args.pop("sort")
        if "author" in args:
            args["authors"] = args.pop("author")
        books = Book.objects.select_related("genre", "publisher").prefetch_related("authors").filter(**args)
        if query:
            # SQLite не умеет менять регистр кириллицы в LIKE.
            ids = [a.pk for a in Author.objects.all() if query in a.name.casefold()]
            books = books.filter(Q(search__contains=query) | Q(authors__in=ids))
        return books.distinct().order_by(sort, "id")


class Details(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = Edition
    queryset = Book.objects.all()


class StaffCatalog(Catalog, generics.ListCreateAPIView):
    permission_classes = [IsManager]


class EditBook(generics.RetrieveUpdateAPIView):
    permission_classes = [IsManager]
    serializer_class = Edition
    queryset = Book.objects.all()
    http_method_names = ["get", "patch", "options"]
