import type { Metadata } from "next";
import { ConfirmEmailForm } from "@/components/forms";

export const metadata: Metadata = { title: "Confirm your email address" };

// A button, not an automatic step: mail programs open links to scan them, which would
// otherwise use up the link, or confirm an address nobody meant to confirm.
export default async function Page({ searchParams }: PageProps<"/confirm-email">) {
  const { token } = await searchParams;
  return (
    <section className="panel">
      <h1>Confirm your email address</h1>
      <p>If you registered on the placement portal, confirm your address to finish.</p>
      <ConfirmEmailForm token={String(token ?? "")} />
    </section>
  );
}
