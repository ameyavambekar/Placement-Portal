import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Check your email" };

export default function Page() {
  return (
    <section className="panel">
      <h1>Check your email</h1>
      <p>
        We have sent you an email with a link. Open it within 24 hours to confirm your
        address. You can sign in after that.
      </p>
      <p>
        Nothing there? Check the spam folder. To get a new link,{" "}
        <Link href="/sign-in">sign in</Link> with the password you just chose.
      </p>
    </section>
  );
}
