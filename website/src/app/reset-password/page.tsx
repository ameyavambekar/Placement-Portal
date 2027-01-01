import type { Metadata } from "next";
import Link from "next/link";
import { ResetPasswordForm } from "@/components/forms";

export const metadata: Metadata = { title: "Choose a new password" };

export default async function Page({ searchParams }: PageProps<"/reset-password">) {
  const { token } = await searchParams;
  return (
    <section className="panel">
      <h1>Choose a new password</h1>
      <p>You will be signed out on every device that is signed in now.</p>
      <ResetPasswordForm token={String(token ?? "")} />
      <p>
        <Link href="/forgot-password">Ask for a new link</Link>
      </p>
    </section>
  );
}
