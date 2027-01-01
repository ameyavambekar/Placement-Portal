from concurrent.futures import ThreadPoolExecutor

from .support import PASSWORD, ApiTestCase

ASHA = "asha@example.com"
OTHER = "a different password"


class RegisterTest(ApiTestCase):
    def test_account_works_only_after_confirming(self):
        self.register(ASHA)
        self.assert_error(self.sign_in(ASHA), 403, "email_not_confirmed")
        self.post("confirm-email", token=self.link_token(ASHA))
        answer = self.sign_in(ASHA)
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(answer.json()["user"], {"email": ASHA, "role": "graduate"})

    def test_nobody_can_register_as_admin(self):
        error = self.assert_error(self.register(ASHA, "admin"), 422, "invalid_input")
        self.assertEqual(error["fields"], {"role": "Choose graduate or employer."})
        self.assertEqual(self.emails(ASHA), [])

    def test_mistakes_are_explained_by_field_without_repeating_them(self):
        answer = self.register("not-an-email", password="short")
        error = self.assert_error(answer, 422, "invalid_input")
        self.assertEqual(set(error["fields"]), {"email", "password"})
        self.assertNotIn("short", answer.text)

    def test_registering_twice_answers_the_same_and_changes_nothing(self):
        first = self.register(ASHA)
        self.post("confirm-email", token=self.link_token(ASHA))
        again = self.register(ASHA.upper(), password=OTHER)
        self.assertEqual((again.status_code, again.text), (first.status_code, first.text))
        self.assertIn("already have an account", self.emails(ASHA)[-1]["Subject"])
        self.assert_error(self.sign_in(ASHA, OTHER), 401, "wrong_sign_in")
        self.assertEqual(self.sign_in(ASHA).status_code, 200)

    def test_link_activates_the_password_it_was_sent_for(self):
        self.register(ASHA)
        link = self.link_token(ASHA)
        self.register(ASHA, password=OTHER)  # Someone else tries the same address.
        self.post("confirm-email", token=link)
        self.assertEqual(self.sign_in(ASHA).status_code, 200)
        self.assert_error(self.sign_in(ASHA, OTHER), 401, "wrong_sign_in")
        second = self.post("confirm-email", token=self.link_token(ASHA))
        self.assert_error(second, 400, "bad_link")

    def test_signing_in_unconfirmed_sends_a_new_link(self):
        self.register(ASHA)
        old = self.link_token(ASHA)
        self.sign_in(ASHA)
        self.assert_error(self.post("confirm-email", token=old), 400, "bad_link")
        answer = self.post("confirm-email", token=self.link_token(ASHA))
        self.assertEqual(answer.status_code, 200)

    def test_confirm_link_works_once_and_expires(self):
        self.register(ASHA)
        link = self.link_token(ASHA)
        self.post("confirm-email", token=link)
        self.assert_error(self.post("confirm-email", token=link), 400, "bad_link")
        self.start(confirm_link_seconds=-1)
        self.register("late@example.com")
        answer = self.post("confirm-email", token=self.link_token("late@example.com"))
        self.assert_error(answer, 400, "bad_link")

    def test_emails_to_one_address_are_limited(self):
        for _ in range(5):
            self.assertEqual(self.register(ASHA).status_code, 202)
        self.assert_error(self.register(ASHA), 429, "too_many_emails")
        self.assertEqual(len(self.emails(ASHA)), 5)


class SignInTest(ApiTestCase):
    def test_secrets_are_stored_only_as_hashes(self):
        token = self.session(ASHA)
        user = self.sql("SELECT password_hash FROM users")[0]
        self.assertTrue(user["password_hash"].startswith("$argon2id$"))
        stored = self.sql("SELECT token_hash FROM sessions")[0]
        self.assertNotEqual(stored["token_hash"], token)

    def test_wrong_password_and_unknown_address_look_the_same(self):
        self.make_user(ASHA)
        wrong = self.sign_in(ASHA, OTHER)
        unknown = self.sign_in("nobody@example.com", OTHER)
        self.assert_error(wrong, 401, "wrong_sign_in")
        self.assertEqual(wrong.text, unknown.text)

    def test_repeated_failures_are_blocked_even_with_the_right_password(self):
        self.make_user(ASHA)
        for _ in range(5):
            self.assert_error(self.sign_in(ASHA, OTHER), 401, "wrong_sign_in")
        answer = self.sign_in(ASHA)
        self.assert_error(answer, 429, "too_many_attempts")
        self.assertEqual(answer.headers["Retry-After"], "900")

    def test_failures_at_the_same_moment_cannot_pass_the_limit(self):
        with ThreadPoolExecutor(8) as pool:
            answers = list(pool.map(lambda _: self.sign_in(ASHA, OTHER), range(12)))
        codes = [a.status_code for a in answers]
        self.assertEqual((codes.count(401), codes.count(429)), (5, 7))

    def test_block_ends_after_a_while(self):
        self.make_user(ASHA)
        for _ in range(6):
            self.sign_in(ASHA, OTHER)
        self.sql("UPDATE attempts SET created_at = created_at - 901")
        self.assertEqual(self.sign_in(ASHA).status_code, 200)

    def test_successful_sign_ins_are_not_counted(self):
        self.make_user(ASHA)
        for _ in range(7):
            self.assertEqual(self.sign_in(ASHA).status_code, 200)

    def test_sessions_expire(self):
        token = self.session(ASHA)
        self.assertEqual(self.get("me", token).status_code, 200)
        self.sql("UPDATE sessions SET expires_at = 1")
        self.assert_error(self.get("me", token), 401, "not_signed_in")

    def test_signing_out_ends_only_that_session(self):
        first = self.session(ASHA)
        second = self.sign_in(ASHA).json()["token"]
        self.assertEqual(self.post("sign-out", first).status_code, 204)
        self.assert_error(self.get("me", first), 401, "not_signed_in")
        self.assertEqual(self.get("me", second).status_code, 200)


class RoleTest(ApiTestCase):
    def test_each_role_reaches_only_its_own_home(self):
        roles = ("graduate", "employer", "admin")
        for role in roles:
            token = self.session(f"{role}@example.com", role)
            for home in roles:
                with self.subTest(role=role, home=home):
                    answer = self.get(f"{home}/home", token)
                    if home == role:
                        self.assertEqual(answer.json()["role"], role)
                    else:
                        self.assert_error(answer, 403, "wrong_role")

    def test_protected_addresses_need_a_session(self):
        for path in ("me", "graduate/home", "employer/home", "admin/home"):
            for token in (None, "made-up"):
                with self.subTest(path=path, token=token):
                    self.assert_error(self.get(path, token), 401, "not_signed_in")


class ResetPasswordTest(ApiTestCase):
    def reset(self, token: str, password: str = OTHER):
        return self.post("reset-password", token=token, password=password)

    def test_reset_changes_the_password_and_ends_sessions(self):
        session = self.session(ASHA)
        self.post("forgot-password", email=ASHA)
        self.assertEqual(self.reset(self.link_token(ASHA)).status_code, 200)
        self.assert_error(self.get("me", session), 401, "not_signed_in")
        self.assert_error(self.sign_in(ASHA), 401, "wrong_sign_in")
        self.assertEqual(self.sign_in(ASHA, OTHER).status_code, 200)

    def test_link_works_once_and_cancels_older_links(self):
        self.make_user(ASHA)
        self.post("forgot-password", email=ASHA)
        older = self.link_token(ASHA)
        self.post("forgot-password", email=ASHA)
        link = self.link_token(ASHA)
        self.assertEqual(self.reset(link).status_code, 200)
        self.assert_error(self.reset(link, PASSWORD), 400, "bad_link")
        self.assert_error(self.reset(older, PASSWORD), 400, "bad_link")

    def test_link_expires(self):
        self.make_user(ASHA)
        self.start(reset_link_seconds=-1)
        self.post("forgot-password", email=ASHA)
        self.assert_error(self.reset(self.link_token(ASHA)), 400, "bad_link")

    def test_does_not_reveal_whether_an_address_has_an_account(self):
        self.make_user(ASHA)
        for _ in range(6):
            known = self.post("forgot-password", email=ASHA)
            unknown = self.post("forgot-password", email="nobody@example.com")
            self.assertEqual(known.status_code, unknown.status_code)
            self.assertEqual(known.text, unknown.text)
        self.assertEqual(self.emails("nobody@example.com"), [])

    def test_reset_lifts_the_block_on_sign_in(self):
        self.make_user(ASHA)
        for _ in range(6):
            self.sign_in(ASHA, OTHER)
        self.post("forgot-password", email=ASHA)
        self.reset(self.link_token(ASHA))
        self.assertEqual(self.sign_in(ASHA, OTHER).status_code, 200)
