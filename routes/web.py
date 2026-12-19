from app.controllers.home_controller import HomeController
from core.router import Router


def register_routes(router: Router) -> None:
    home = HomeController()
    router.get("/", home.index).name("home")
    router.get("/health", home.health).name("health")
