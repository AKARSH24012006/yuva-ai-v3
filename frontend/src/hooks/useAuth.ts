import { useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import type { AuthToken } from "@/types/api";

interface LoginPayload { email: string; password: string; }

export function useLogin() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: LoginPayload) => {
      const { data } = await apiClient.post<AuthToken>("/auth/login", payload);
      return data;
    },
    onSuccess: (data) => {
      localStorage.setItem("yuva_access_token", data.access_token);
      queryClient.invalidateQueries({ queryKey: ["me"] });
    },
  });
}

export function logout() {
  localStorage.removeItem("yuva_access_token");
  window.location.href = "/login";
}
