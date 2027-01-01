import type { Metadata } from "next";
import Link from "next/link";
import { SignInForm } from "@/components/forms";
import { redirectIfSignedIn } from "@/server/session";

export const metadata: Metadata = { title: "Sign in" };

const NOTICES: Record<string, string> = {
  confirmed: "Your email address is confirmed. You can sign in now.",
  reset: "Your password is changed. Sign in with the new one.",
  "signed-out": "You are signed out.",
};

export default async function Page({ searchParams }: PageProps<"/sign-in">) {
  await redirectIfSignedIn();
  const notice = NOTICES[String((await searchParams).done)];
  return (
    <section className="panel">
      <h1>Sign in</h1>
      {notice && (
        <p className="notice" role="status">
          {notice}
        </p>
      )}
      <SignInForm />
      <p>
        <Link href="/forgot-password">Forgotten your password?</Link>
      </p>
      <p>
        New here? <Link href="/register">Create an account</Link>
      </p>
    </section>
  );
}
