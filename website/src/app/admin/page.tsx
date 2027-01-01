import type { Metadata } from "next";
import { RoleHome } from "@/components/role-home";

export const metadata: Metadata = { title: "Admin home" };

export default function Page() {
  return (
    <RoleHome role="admin" title="Admin home">
      <p>Graduates to verify and employers to approve will appear here.</p>
    </RoleHome>
  );
}
