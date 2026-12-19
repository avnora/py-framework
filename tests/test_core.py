import time
import unittest
from core import Application, Database, Cache, Event, Security, validate, ValidationError, Auth
from core.extras import Gate, Queue, Storage, SignedUrl, RateLimiter, Feature, Lang, Totp, Sse, OpenApi, Health
from core.platform import (
    Jwt, PasswordHasher, SessionStore, Cookies, Csrf, CircuitBreaker,
    Scheduler, Mailer, Logger, Metrics, SearchIndex, CsvHelper, Markdown, Sitemap, Audit, avnorapy_features,
)
from routes.web import register_routes


class CoreTest(unittest.TestCase):
    def test_01_router_named_and_dynamic(self) -> None:
        app = Application()
        register_routes(app.router)
        self.assertEqual(app.router.route("home"), "/")
        app.router.get("/users/{id}", lambda req, res, _: {"id": req["params"][0]}).name("users.show")
        self.assertEqual(app.router.route("users.show", id=9), "/users/9")
        out = app.router.resolve({"method": "get", "path": "/users/9", "params": []}, {"status": 200})
        self.assertEqual(out, {"id": "9"})

    def test_02_router_404(self) -> None:
        app = Application()
        res = {"status": 200}
        app.router.resolve({"method": "get", "path": "/nope"}, res)
        self.assertEqual(res["status"], 404)

    def test_03_router_post_put_patch_delete(self) -> None:
        app = Application()
        app.router.post("/r", lambda *_: "post")
        app.router.put("/r", lambda *_: "put")
        app.router.patch("/r", lambda *_: "patch")
        app.router.delete("/r", lambda *_: "del")
        for m, exp in [("post", "post"), ("put", "put"), ("patch", "patch"), ("delete", "del")]:
            self.assertEqual(app.router.resolve({"method": m, "path": "/r"}, {"status": 200}), exp)

    def test_04_router_global_middleware(self) -> None:
        app = Application()
        hits = []
        app.router.use(lambda r, s, n: (hits.append(1), n())[1])
        app.router.get("/x", lambda *_: "ok")
        self.assertEqual(app.router.resolve({"method": "get", "path": "/x"}, {"status": 200}), "ok")
        self.assertEqual(hits, [1])

    def test_05_di_bind_and_singleton(self) -> None:
        app = Application()
        app.singleton("s", lambda _: object())
        self.assertIs(app.make("s"), app.make("s"))
        app.bind("b", lambda _: object())
        self.assertIsNot(app.make("b"), app.make("b"))

    def test_06_database_insert_and_first(self) -> None:
        db = Database(":memory:")
        db.execute("CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)")
        db.table("items").insert({"name": "Avnora"})
        self.assertEqual(db.table("items").where("name", "Avnora").first()["name"], "Avnora")

    def test_07_database_update_and_count(self) -> None:
        db = Database(":memory:")
        db.execute("CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)")
        db.table("items").insert({"name": "A"})
        db.table("items").where("name", "A").update({"name": "B"})
        self.assertEqual(db.table("items").where("name", "B").count(), 1)

    def test_08_database_delete(self) -> None:
        db = Database(":memory:")
        db.execute("CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)")
        db.table("items").insert({"name": "A"})
        self.assertEqual(db.table("items").where("name", "A").delete(), 1)
        self.assertEqual(db.table("items").count(), 0)

    def test_09_database_limit(self) -> None:
        db = Database(":memory:")
        db.execute("CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)")
        for i in range(4):
            db.table("items").insert({"name": f"I{i}"})
        self.assertEqual(len(db.table("items").limit(2).get()), 2)

    def test_10_cache_put_and_get(self) -> None:
        Cache.clear()
        Cache.put("k", "v", 60)
        self.assertEqual(Cache.get("k"), "v")

    def test_11_cache_ttl_expiration(self) -> None:
        Cache.clear()
        Cache.put("exp", "v", 0)
        Cache._store["exp"] = ("v", time.time() - 1)
        self.assertIsNone(Cache.get("exp"))

    def test_12_event_dispatch(self) -> None:
        Event.clear()
        hits = []
        Event.listen("ev", lambda p: hits.append(p))
        self.assertEqual(Event.dispatch("ev", 42), 1)
        self.assertEqual(hits, [42])

    def test_13_security_sha256(self) -> None:
        self.assertEqual(len(Security.sha256("avnora")), 64)

    def test_14_security_hmac(self) -> None:
        sig = Security.hmac_sign("sec", "msg")
        self.assertTrue(Security.hmac_verify("sec", "msg", sig))
        self.assertFalse(Security.hmac_verify("sec", "bad", sig))

    def test_15_validate_email_and_required(self) -> None:
        with self.assertRaises(ValidationError):
            validate({"email": "bad"}, {"email": "required|email", "name": "required"})

    def test_16_validate_min_length(self) -> None:
        with self.assertRaises(ValidationError):
            validate({"pw": "12"}, {"pw": "required|min:6"})
        self.assertEqual(validate({"pw": "123456"}, {"pw": "required|min:6"})["pw"], "123456")

    def test_17_auth_bearer_token(self) -> None:
        tok = Auth.create_token({"id": 7, "role": "admin"})
        self.assertEqual(Auth.user_from_token(f"Bearer {tok}")["id"], 7)

    def test_18_gate_allows_and_denies(self) -> None:
        Gate.define("edit", lambda u: u.get("role") == "admin")
        self.assertTrue(Gate.allows("edit", {"role": "admin"}))
        self.assertFalse(Gate.allows("edit", {"role": "guest"}))

    def test_19_queue_push_and_work(self) -> None:
        out = []
        Queue.push(lambda p: out.append(p), "job1")
        self.assertEqual(Queue.pending_count(), 1)
        self.assertTrue(Queue.work_once())
        self.assertEqual(out, ["job1"])

    def test_20_queue_empty_returns_false(self) -> None:
        self.assertFalse(Queue.work_once())

    def test_21_storage_put_get_delete(self) -> None:
        Storage.put("a.txt", "avnora")
        self.assertTrue(Storage.exists("a.txt"))
        self.assertEqual(Storage.get("a.txt"), "avnora")
        self.assertTrue(Storage.delete("a.txt"))
        self.assertFalse(Storage.exists("a.txt"))

    def test_22_signed_url_valid_and_tampered(self) -> None:
        u = SignedUrl.create("/dl/1", "sec", 60)
        self.assertTrue(SignedUrl.verify(u, "sec"))
        self.assertFalse(SignedUrl.verify(u + "x", "sec"))

    def test_23_signed_url_expired(self) -> None:
        u = SignedUrl.create("/dl/1", "sec", -5)
        self.assertFalse(SignedUrl.verify(u, "sec"))

    def test_24_rate_limiter(self) -> None:
        rl = RateLimiter(2)
        self.assertTrue(rl.allow("ip"))
        self.assertTrue(rl.allow("ip"))
        self.assertFalse(rl.allow("ip"))

    def test_25_feature_flags(self) -> None:
        Feature.define("beta", lambda u: u == "vip")
        self.assertTrue(Feature.active("beta", "vip"))
        self.assertFalse(Feature.active("beta", "free"))

    def test_26_lang_interpolation(self) -> None:
        Lang.load("en", {"hi": "Hello :name"})
        self.assertEqual(Lang.get("hi", name="Imran"), "Hello Imran")

    def test_27_totp_2fa(self) -> None:
        sec = Totp.generate_secret()
        code = Totp.code(sec)
        self.assertTrue(Totp.verify(sec, code))
        self.assertFalse(Totp.verify(sec, "000000"))

    def test_28_sse_formatting(self) -> None:
        f = Sse.format_event("ping", {"ok": True}, "1")
        self.assertIn("id: 1\n", f)
        self.assertIn("event: ping\n", f)

    def test_29_openapi_spec(self) -> None:
        app = Application()
        register_routes(app.router)
        spec = OpenApi.generate(app.router)
        self.assertEqual(spec["openapi"], "3.0.3")
        self.assertIn("/health", spec["paths"])

    def test_30_health_check(self) -> None:
        self.assertEqual(Health.check()["status"], "ok")

    def test_31_jwt_pbkdf2_session_cookies_and_csrf(self) -> None:
        tok = Jwt.sign_hs256({"sub": "u1"}, "sec")
        self.assertEqual(Jwt.verify_hs256(tok, "sec")["sub"], "u1")
        self.assertIsNone(Jwt.verify_hs256(tok, "wrong"))

        h = PasswordHasher.hash("pw123")
        self.assertTrue(PasswordHasher.verify("pw123", h))
        self.assertFalse(PasswordHasher.verify("wrong", h))

        sid = SessionStore.create()
        SessionStore.flash(sid, "msg", "Saved")
        self.assertEqual(SessionStore.pull_flash(sid, "msg"), "Saved")
        self.assertIsNone(SessionStore.pull_flash(sid, "msg"))

        c = Cookies.serialize("sid", sid)
        self.assertEqual(Cookies.parse(c)["sid"], sid)
        ct = Csrf.token()
        self.assertTrue(Csrf.verify(ct, ct))

    def test_32_platform_services_and_150_plus_features(self) -> None:
        cb = CircuitBreaker(2)
        for _ in range(2):
            with self.assertRaises(ValueError):
                cb.exec(lambda: (_ for _ in ()).throw(ValueError("boom")))
        self.assertEqual(cb.state, "OPEN")

        Scheduler.clear()
        Scheduler.call("cleanup", lambda: None)
        self.assertEqual(Scheduler.run_all(), ["cleanup"])

        Mailer.send("dev@avnora.dev", "Hi", "<p>Hello</p>")
        Logger.info("ok")
        Metrics.record(False)
        self.assertIn("avnorapy_requests_total", Metrics.prometheus())

        SearchIndex.add("1", "AvnoraPy beats Django")
        self.assertEqual(SearchIndex.search("django"), ["1"])
        self.assertEqual(CsvHelper.parse("id,name\n1,Avnora")[0]["name"], "Avnora")
        self.assertEqual(Markdown.to_html("# Hi **Avnora**"), "<h1>Hi <strong>Avnora</strong></h1>")
        Audit.record("create", "User", 1)
        self.assertGreaterEqual(len(avnorapy_features()), 150)


if __name__ == "__main__":
    unittest.main()
