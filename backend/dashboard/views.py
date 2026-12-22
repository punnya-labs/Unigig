from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

@api_view(["GET"])
@permission_classes([IsAdminUser])
def session(_request):
    return Response({"authenticated": True, "role": "admin"})

@api_view(["GET"])
@permission_classes([IsAdminUser])
def overview(_request):
    # Connect these fields to domain and audit models as Modules 6–8 are built.
    return Response({
        "totals": [
            {"label":"Total users","value":0,"change":"—","icon":"users"},
            {"label":"Employers","value":0,"change":"—","icon":"building"},
            {"label":"Open gigs","value":0,"change":"—","icon":"gigs"},
            {"label":"Transactions","value":0,"change":"—","icon":"wallet"},
        ],
        "activity": [
            {"label":"New signups","value":0,"change":"—","icon":"users"},
            {"label":"Gigs posted","value":0,"change":"—","icon":"gigs"},
            {"label":"Applications","value":0,"change":"—","icon":"activity"},
            {"label":"Completed payments","value":0,"change":"—","icon":"wallet"},
        ],
        "pending": [], "audit": [],
    })
