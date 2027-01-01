import type { Metadata } from "next";
import Link from "next/link";
import { RegisterForm } from "@/components/forms";
import { redirectIfSignedIn } from "@/server/session";

export const metadata: Metadata = { title: "Create an account" };

export default async function Page({ searchParams }: PageProps<"/register">) {
  await redirectIfSignedIn();
  const { role } = await searchParams;
  return (
    <section className="panel">
      <h1>Create an account</h1>
      <RegisterForm role={typeof role === "string" ? role : undefined} />
      <p>
        Already have an account? <Link href="/sign-in">Sign in</Link>
      </p>
    </section>
  );
}
