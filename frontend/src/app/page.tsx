"use client";

import { getToken } from "@/lib/api";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

export default function Home() {
  const router = useRouter();
  useEffect(() => {
    router.replace(getToken() ? "/patients" : "/login");
  }, [router]);
  return null;
}
