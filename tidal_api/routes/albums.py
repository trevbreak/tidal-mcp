"""Album and favourite-collection route implementation logic."""
from tidal_api.browser_session import BrowserSession
from tidal_api.utils import format_track_data, fetch_all_items


def get_album_tracks(session: BrowserSession, album_id: str) -> tuple:
    """Return an album's metadata plus all of its tracks (with popularity)."""
    try:
        album = session.album(int(album_id))
    except Exception as e:
        return {"error": f"Album {album_id} not found: {e}"}, 404

    try:
        tracks = fetch_all_items(
            lambda limit, offset: list(album.tracks(limit=limit, offset=offset)),
            max_items=album.num_tracks or 200,
            page_size=100,
        )
    except Exception as e:
        return {"error": f"Failed to fetch album tracks: {e}"}, 500

    release_date = getattr(album, 'release_date', None)
    return {
        "album": {
            "id": str(album.id),
            "title": album.name,
            "artist": album.artist.name if album.artist else None,
            "artist_id": str(album.artist.id) if album.artist else None,
            "release_date": release_date.isoformat() if release_date else None,
            "num_tracks": getattr(album, 'num_tracks', None),
            "popularity": getattr(album, 'popularity', None),
            "cover_url": album.image(640) if getattr(album, 'cover', None) else None,
        },
        "tracks": [format_track_data(t) for t in tracks],
    }, 200


def get_favorite_artists(session: BrowserSession, limit: int = 2000) -> tuple:
    """The user's favourite artists — used to exclude known artists from discovery."""
    try:
        favorites = session.user.favorites
        artists = fetch_all_items(
            lambda limit, offset: list(favorites.artists(limit=limit, offset=offset)),
            max_items=limit,
            page_size=100,
        )
        return {
            "artists": [{"id": str(a.id), "name": a.name} for a in artists],
            "count": len(artists),
        }, 200
    except Exception as e:
        return {"error": f"Failed to fetch favourite artists: {e}"}, 500


def get_favorite_albums(session: BrowserSession, limit: int = 2000) -> tuple:
    """The user's favourite albums — their artists count as already known."""
    try:
        favorites = session.user.favorites
        albums = fetch_all_items(
            lambda limit, offset: list(favorites.albums(limit=limit, offset=offset)),
            max_items=limit,
            page_size=100,
        )
        return {
            "albums": [
                {
                    "id": str(a.id),
                    "title": a.name,
                    "artist": a.artist.name if a.artist else None,
                    "artist_id": str(a.artist.id) if a.artist else None,
                }
                for a in albums
            ],
            "count": len(albums),
        }, 200
    except Exception as e:
        return {"error": f"Failed to fetch favourite albums: {e}"}, 500


def get_similar_artists(session: BrowserSession, artist_id: str, limit: int = 20) -> tuple:
    """TIDAL's 'similar artists' for one artist — a taste-similarity signal."""
    try:
        artist = session.artist(int(artist_id))
        similar = artist.get_similar()[:limit]
        return {
            "artist": {"id": str(artist.id), "name": artist.name},
            "similar": [{"id": str(a.id), "name": a.name} for a in similar],
        }, 200
    except Exception as e:
        # Artists with no similar list raise in tidalapi; treat as empty, not an error.
        if "404" in str(e) or "not found" in str(e).lower():
            return {"artist": {"id": str(artist_id), "name": None}, "similar": []}, 200
        return {"error": f"Failed to fetch similar artists: {e}"}, 500
