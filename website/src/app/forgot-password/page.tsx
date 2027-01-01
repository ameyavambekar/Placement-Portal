import type { Metadata } from "next";
import Link from "next/link";
import { ForgotPasswordForm } from "@/components/forms";

export const metadata: Metadata = { title: "Reset your password" };

export default function Page() {
  return (
    <section className="panel">
      <h1>Reset your password</h1>
      <p>Enter your email address and we will send you a link to choose a new one.</p>
      <ForgotPasswordForm />
      <p>
        <Link href="/sign-in">Back to sign in</Link>
      </p>
    </section>
  );
}
