import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.application import Application
from core.router import Router
from core.database import Database
from core.cache import Cache, Event, Security, Auth, validate, ValidationError
from core.extras import Gate, Queue, Storage, SignedUrl, RateLimiter, Feature, Lang, Health, OpenApi, Sse, Totp
from core.platform import (
    Jwt, PasswordHasher, SessionStore, Cookies, Csrf, CircuitBreaker,
    Scheduler, Mailer, Logger, Metrics, SearchIndex, CsvHelper, Markdown, Sitemap, Audit, avnorapy_features,
)


class FrameworkParityTest(unittest.TestCase):
    # 1-5: Application & DI
    def test_01_application_sets_static_app_and_config(self):
        app = Application({"env": "test"})
        self.assertIs(Application.app, app)
        self.assertEqual(app.config["env"], "test")

    def test_02_application_make_missing_returns_none(self):
        app = Application()
        self.assertIsNone(app.make("missing.service"))

    def test_03_application_bind_is_transient(self):
        app = Application()
        app.bind("obj", lambda _a: object())
        self.assertIsNot(app.make("obj"), app.make("obj"))

    def test_04_application_singleton_reuses_instance(self):
        app = Application()
        app.singleton("cfg", lambda _a: {"v": 1})
        self.assertIs(app.make("cfg"), app.make("cfg"))

    def test_05_application_bind_receives_app_instance(self):
        app = Application({"port": 8080})
        app.bind("port", lambda a: a.config["port"])
        self.assertEqual(app.make("port"), 8080)

    # 6-14: Router
    def test_06_router_missing_named_route_raises_key_error(self):
        rt = Router()
        with self.assertRaises(KeyError):
            rt.route("nope")

    def test_07_router_named_route_multiple_params(self):
        rt = Router()
        rt.get("/orgs/{org}/repos/{repo}", lambda r, s: "ok").name("repo")
        self.assertEqual(rt.route("repo", org="avnora", repo="py"), "/orgs/avnora/repos/py")

    def test_08_router_method_mismatch_returns_404(self):
        rt = Router()
        rt.get("/only", lambda r, s: "ok")
        res = {"status": 200}
        out = rt.resolve({"method": "post", "path": "/only"}, res)
        self.assertEqual(res["status"], 404)
        self.assertEqual(out["message"], "Not Found")

    def test_09_router_normalizes_trailing_slash(self):
        rt = Router()
        rt.get("/hello/", lambda r, s, n: "world")
        res = {"status": 200}
        self.assertEqual(rt.resolve({"method": "get", "path": "/hello"}, res), "world")

    def test_10_router_multiple_global_middlewares_in_order(self):
        rt = Router()
        order = []
        rt.use(lambda req, res, nxt: (order.append("m1"), nxt())[1])
        rt.use(lambda req, res, nxt: (order.append("m2"), nxt())[1])
        rt.get("/t", lambda req, res, nxt: (order.append("h"), "done")[1])
        out = rt.resolve({"method": "get", "path": "/t"}, {"status": 200})
        self.assertEqual(out, "done")
        self.assertEqual(order, ["m1", "m2", "h"])

    def test_11_router_middleware_short_circuit_skips_handler(self):
        rt = Router()
        called = []
        rt.use(lambda req, res, nxt: {"blocked": True})
        rt.get("/p", lambda req, res, nxt: called.append(1))
        out = rt.resolve({"method": "get", "path": "/p"}, {"status": 200})
        self.assertEqual(out, {"blocked": True})
        self.assertEqual(called, [])

    def test_12_router_route_specific_middleware_chain(self):
        rt = Router()
        rt.get(
            "/chain",
            lambda req, res, nxt: (res.setdefault("tags", []).append("mw"), nxt())[1],
            lambda req, res, nxt: (res["tags"].append("end"), res["tags"])[1],
        )
        res = {"status": 200}
        out = rt.resolve({"method": "get", "path": "/chain"}, res)
        self.assertEqual(out, ["mw", "end"])

    def test_13_router_resolve_defaults_to_get_root(self):
        rt = Router()
        rt.get("/", lambda r, s, n: "root")
        self.assertEqual(rt.resolve({}, {"status": 200}), "root")

    def test_14_router_put_patch_delete_registered(self):
        rt = Router()
        rt.put("/a", lambda r, s, n: "put")
        rt.patch("/a", lambda r, s, n: "patch")
        rt.delete("/a", lambda r, s, n: "del")
        self.assertEqual(rt.resolve({"method": "put", "path": "/a"}, {"status": 200}), "put")
        self.assertEqual(rt.resolve({"method": "patch", "path": "/a"}, {"status": 200}), "patch")
        self.assertEqual(rt.resolve({"method": "delete", "path": "/a"}, {"status": 200}), "del")

    # 15-24: Database & QueryBuilder
    def _seeded_db(self):
        db = Database(":memory:")
        db.execute("CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, score INTEGER)")
        db.table("items").insert({"name": "Alpha", "score": 10})
        db.table("items").insert({"name": "Beta", "score": 25})
        db.table("items").insert({"name": "Gamma", "score": 5})
        return db

    def test_15_database_where_gt_and_lt(self):
        db = self._seeded_db()
        self.assertEqual(db.table("items").where("score", 10, ">").count(), 1)
        self.assertEqual(db.table("items").where("score", 10, "<").count(), 1)

    def test_16_database_chained_where_and_logic(self):
        db = self._seeded_db()
        rows = db.table("items").where("score", 5, ">").where("name", "Alpha").get()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "Alpha")

    def test_17_database_first_returns_none_on_miss(self):
        db = self._seeded_db()
        self.assertIsNone(db.table("items").where("name", "Missing").first())

    def test_18_database_count_with_where(self):
        db = self._seeded_db()
        self.assertEqual(db.table("items").where("score", 10, ">=").count(), 2)

    def test_19_database_update_with_where_only_affects_matching(self):
        db = self._seeded_db()
        changed = db.table("items").where("name", "Beta").update({"score": 99})
        self.assertEqual(changed, 1)
        self.assertEqual(db.table("items").where("name", "Beta").first()["score"], 99)
        self.assertEqual(db.table("items").where("name", "Alpha").first()["score"], 10)

    def test_20_database_delete_with_where_only_deletes_matching(self):
        db = self._seeded_db()
        deleted = db.table("items").where("score", 10, "<").delete()
        self.assertEqual(deleted, 1)
        self.assertEqual(db.table("items").count(), 2)

    def test_21_database_limit_slices_rows(self):
        db = self._seeded_db()
        self.assertEqual(len(db.table("items").limit(2).get()), 2)

    def test_22_database_insert_returns_incrementing_id(self):
        db = self._seeded_db()
        new_id = db.table("items").insert({"name": "Delta", "score": 50})
        self.assertEqual(new_id, 4)

    def test_23_database_execute_parameterized_sql(self):
        db = self._seeded_db()
        db.execute("DELETE FROM items WHERE name = ?", ["Gamma"])
        self.assertEqual(db.table("items").count(), 2)

    def test_24_database_get_returns_list_of_dicts(self):
        db = self._seeded_db()
        rows = db.table("items").get()
        self.assertEqual(len(rows), 3)
        self.assertIn("name", rows[0])
        self.assertIn("score", rows[0])

    # 25-33: Cache, Event, Security
    def test_25_cache_get_default_on_miss(self):
        Cache.clear()
        self.assertEqual(Cache.get("missing", "def"), "def")

    def test_26_cache_zero_ttl_persists(self):
        Cache.clear()
        Cache.put("forever", 42, 0)
        self.assertEqual(Cache.get("forever"), 42)

    def test_27_cache_overwrite_existing_key(self):
        Cache.clear()
        Cache.put("k", "v1", 60)
        Cache.put("k", "v2", 60)
        self.assertEqual(Cache.get("k"), "v2")

    def test_28_cache_clear_empties_store(self):
        Cache.put("x", 1, 60)
        Cache.clear()
        self.assertIsNone(Cache.get("x"))

    def test_29_event_clear_removes_listeners(self):
        Event.clear()
        Event.listen("ev", lambda p: None)
        Event.clear()
        self.assertEqual(Event.dispatch("ev"), 0)

    def test_30_event_dispatch_multiple_listeners(self):
        Event.clear()
        hits = []
        Event.listen("ping", lambda p: hits.append(p))
        Event.listen("ping", lambda p: hits.append(p * 2))
        count = Event.dispatch("ping", 3)
        self.assertEqual(count, 2)
        self.assertEqual(hits, [3, 6])

    def test_31_security_sha256_deterministic_64_hex(self):
        h1 = Security.sha256("avnorapy")
        h2 = Security.sha256("avnorapy")
        self.assertEqual(h1, h2)
        self.assertEqual(len(h1), 64)

    def test_32_security_hmac_rejects_wrong_secret(self):
        sig = Security.hmac_sign("s1", "msg")
        self.assertFalse(Security.hmac_verify("s2", "msg", sig))

    def test_33_security_hmac_rejects_tampered_message(self):
        sig = Security.hmac_sign("s1", "msg")
        self.assertFalse(Security.hmac_verify("s1", "tampered", sig))

    # 34-41: Validator & Auth
    def test_34_validate_skips_optional_empty_fields(self):
        out = validate({"name": "Avnora"}, {"name": "required", "bio": "min:10"})
        self.assertEqual(out, {"name": "Avnora"})

    def test_35_validate_required_rejects_none_and_empty_string(self):
        for v in (None, ""):
            with self.assertRaises(ValidationError) as ctx:
                validate({"title": v}, {"title": "required"})
            self.assertIn("title", ctx.exception.errors)

    def test_36_validate_min_exact_boundary_passes(self):
        out = validate({"pw": "abc"}, {"pw": "min:3"})
        self.assertEqual(out, {"pw": "abc"})

    def test_37_validate_email_valid_passes(self):
        out = validate({"email": "dev@avnora.dev"}, {"email": "required|email"})
        self.assertEqual(out["email"], "dev@avnora.dev")

    def test_38_validation_error_exposes_errors_dict(self):
        with self.assertRaises(ValidationError) as ctx:
            validate({"email": "bad", "pw": "1"}, {"email": "email", "pw": "min:5"})
        self.assertIn("email", ctx.exception.errors)
        self.assertIn("pw", ctx.exception.errors)

    def test_39_auth_raw_token_without_bearer(self):
        tok = Auth.create_token({"id": 77, "name": "Ada"})
        user = Auth.user_from_token(tok)
        self.assertEqual(user["id"], 77)
        self.assertEqual(Auth.user_from_token(f"Bearer {tok}")["name"], "Ada")

    def test_40_auth_empty_token_returns_none(self):
        self.assertIsNone(Auth.user_from_token(""))
        self.assertIsNone(Auth.user_from_token("Bearer "))

    def test_41_auth_invalid_token_returns_none(self):
        self.assertIsNone(Auth.user_from_token("Bearer invalid_token"))

    # 42-52: Extras
    def test_42_gate_denies_none_user_and_undefined_ability(self):
        Gate.define("edit", lambda u: True)
        self.assertFalse(Gate.allows("edit", None))
        self.assertFalse(Gate.allows("undefined_ability", {"id": 1}))

    def test_43_gate_forwards_extra_args(self):
        Gate.define("own", lambda u, doc: u["id"] == doc["owner"])
        self.assertTrue(Gate.allows("own", {"id": 5}, {"owner": 5}))
        self.assertFalse(Gate.allows("own", {"id": 5}, {"owner": 9}))

    def test_44_queue_fifo_order_and_pending_count(self):
        while Queue.work_once():
            pass
        order = []
        Queue.push(lambda p: order.append(p), "first")
        Queue.push(lambda p: order.append(p), "second")
        self.assertEqual(Queue.pending_count(), 2)
        self.assertTrue(Queue.work_once())
        self.assertTrue(Queue.work_once())
        self.assertEqual(order, ["first", "second"])
        self.assertEqual(Queue.pending_count(), 0)

    def test_45_storage_miss_and_overwrite(self):
        self.assertIsNone(Storage.get("missing.txt"))
        Storage.put("a.txt", "one")
        Storage.put("a.txt", "two")
        self.assertEqual(Storage.get("a.txt"), "two")
        Storage.delete("a.txt")

    def test_46_storage_delete_missing_returns_false(self):
        self.assertFalse(Storage.delete("does_not_exist.txt"))

    def test_47_signed_url_rejects_wrong_secret(self):
        u = SignedUrl.create("/dl", "sec1", 60)
        self.assertFalse(SignedUrl.verify(u, "sec2"))

    def test_48_rate_limiter_isolates_keys(self):
        rl = RateLimiter(1)
        self.assertTrue(rl.allow("ip1"))
        self.assertFalse(rl.allow("ip1"))
        self.assertTrue(rl.allow("ip2"))

    def test_49_feature_callable_receives_context(self):
        Feature.define("vip", lambda ctx: bool(ctx and ctx.get("tier") == "pro"))
        self.assertTrue(Feature.active("vip", {"tier": "pro"}))
        self.assertFalse(Feature.active("vip", {"tier": "free"}))

    def test_50_lang_missing_key_falls_back_to_key(self):
        self.assertEqual(Lang.get("untranslated.key"), "untranslated.key")

    def test_51_totp_code_is_6_digits_and_rejects_bad_code(self):
        sec = Totp.generate_secret(16)
        self.assertEqual(len(sec), 16)
        self.assertEqual(len(Totp.code(sec)), 6)
        self.assertFalse(Totp.verify(sec, "bad"))

    def test_52_sse_format_without_id_and_with_dict_payload(self):
        frame = Sse.format_event("update", {"ok": True})
        self.assertNotIn("id:", frame)
        self.assertIn("event: update\n", frame)
        self.assertIn('"ok": true', frame)

    # 53-68: Platform
    def test_53_jwt_rejects_malformed_and_wrong_secret(self):
        tok = Jwt.sign_hs256({"sub": "1"}, "s1")
        self.assertIsNone(Jwt.verify_hs256("a.b", "s1"))
        self.assertIsNone(Jwt.verify_hs256(tok, "s2"))

    def test_54_jwt_preserves_nested_claims(self):
        tok = Jwt.sign_hs256({"sub": "1", "roles": ["admin", "dev"]}, "sec")
        claims = Jwt.verify_hs256(tok, "sec")
        self.assertEqual(claims["roles"], ["admin", "dev"])

    def test_55_password_hasher_rejects_wrong_password_and_bad_format(self):
        h = PasswordHasher.hash("secret123")
        self.assertFalse(PasswordHasher.verify("wrong", h))
        self.assertFalse(PasswordHasher.verify("secret123", "no_dollar_sign"))

    def test_56_session_store_missing_returns_default(self):
        self.assertEqual(SessionStore.get("missing_sid", "k", "fb"), "fb")

    def test_57_session_store_pull_flash_missing_returns_none(self):
        self.assertIsNone(SessionStore.pull_flash("missing_sid", "notice"))

    def test_58_cookies_serialize_no_httponly_and_parse_multiple(self):
        hdr = Cookies.serialize("theme", "dark", max_age=60, http_only=False)
        self.assertNotIn("HttpOnly", hdr)
        self.assertIn("theme=dark", hdr)
        self.assertEqual(Cookies.parse("a=1; b=2"), {"a": "1", "b": "2"})

    def test_59_csrf_verify_rejects_empty_and_mismatch(self):
        tok = Csrf.token()
        self.assertFalse(Csrf.verify(tok, ""))
        self.assertFalse(Csrf.verify(tok, "wrong"))

    def test_60_circuit_breaker_opens_and_blocks(self):
        cb = CircuitBreaker(2)
        for _ in range(2):
            with self.assertRaises(ValueError):
                cb.exec(lambda: (_ for _ in ()).throw(ValueError("err")))
        self.assertEqual(cb.state, "OPEN")
        with self.assertRaises(RuntimeError):
            cb.exec(lambda: "ok")

    def test_61_circuit_breaker_resets_failures_on_success(self):
        cb = CircuitBreaker(2)
        with self.assertRaises(ValueError):
            cb.exec(lambda: (_ for _ in ()).throw(ValueError("err")))
        self.assertEqual(cb.exec(lambda: "recovered"), "recovered")
        self.assertEqual(cb.failures, 0)
        self.assertEqual(cb.state, "CLOSED")

    def test_62_scheduler_run_all_and_clear(self):
        Scheduler.clear()
        ran = []
        Scheduler.call("t1", lambda: ran.append(1))
        names = Scheduler.run_all()
        self.assertEqual(names, ["t1"])
        self.assertEqual(ran, [1])
        Scheduler.clear()
        self.assertEqual(Scheduler.run_all(), [])

    def test_63_mailer_send_increments_id(self):
        Mailer._sent.clear()
        m1 = Mailer.send("a@avnora.dev", "S1", "<p>1</p>")
        m2 = Mailer.send("b@avnora.dev", "S2", "<p>2</p>")
        self.assertEqual(m1["id"], 1)
        self.assertEqual(m2["id"], 2)

    def test_64_logger_info_records_level_and_ts(self):
        Logger._logs.clear()
        Logger.info("booted")
        self.assertEqual(Logger._logs[0]["level"], "INFO")
        self.assertIn("ts", Logger._logs[0])

    def test_65_metrics_prometheus_format(self):
        Metrics._requests = 0
        Metrics._errors = 0
        Metrics.record(False)
        Metrics.record(True)
        prom = Metrics.prometheus()
        self.assertIn("avnorapy_requests_total 2", prom)
        self.assertIn("avnorapy_errors_total 1", prom)

    def test_66_search_index_case_insensitive_and_miss(self):
        SearchIndex._docs.clear()
        SearchIndex.add("1", "AvnoraPy Fast Router")
        self.assertEqual(SearchIndex.search("ROUTER"), ["1"])
        self.assertEqual(SearchIndex.search("missing"), [])

    def test_67_csv_helper_parses_multiple_rows(self):
        rows = CsvHelper.parse("id,name\n1,Alpha\n2,Beta")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["name"], "Beta")

    def test_68_markdown_sitemap_audit_openapi_health_and_features(self):
        self.assertEqual(Markdown.to_html("# Title\n**bold**"), "<h1>Title</h1>\n<strong>bold</strong>")
        rt = Router()
        rt.get("/docs", lambda r, s: "ok")
        rt.get("/users/{id}", lambda r, s: "ok")
        xml = Sitemap.generate(rt, "https://avnora.dev/")
        self.assertIn("https://avnora.dev/docs", xml)
        self.assertNotIn("{id}", xml)
        Audit._entries.clear()
        Audit.record("delete", "Item", 9)
        self.assertEqual(Audit._entries[0]["entity_id"], 9)
        self.assertEqual(OpenApi.generate(rt)["openapi"], "3.0.3")
        self.assertEqual(Health.check()["status"], "ok")
        self.assertGreaterEqual(len(avnorapy_features()), 152)
