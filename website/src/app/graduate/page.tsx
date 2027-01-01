import type { Metadata } from "next";
import { RoleHome } from "@/components/role-home";

export const metadata: Metadata = { title: "Graduate home" };

export default function Page() {
  return (
    <RoleHome role="graduate" title="Graduate home">
      <p>Your account is ready. Your profile and job search will appear here.</p>
    </RoleHome>
  );
}
