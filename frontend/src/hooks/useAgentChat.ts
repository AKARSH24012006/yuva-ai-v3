import { useState, useEffect, useRef } from "react";
import { useMutation } from "@tanstack/react-query";

import { apiClient } from "@/lib/api";
import type { AgentChatRequest, AgentChatResponse, PipelineChatResponse } from "@/types/api";

export function useAgentChat() {
  return useMutation({
    mutationFn: async (payload: AgentChatRequest) => {
      const { data } = await apiClient.post<AgentChatResponse>("/agents/chat", payload);
      return data;
    },
  });
}

export function usePipelineChat() {
  return useMutation({
    mutationFn: async (message: string) => {
      const { data } = await apiClient.post<PipelineChatResponse>("/agents/pipeline", { message });
      return data;
    },
  });
}

/**
 * Simulates token-by-token streaming for a completed response string.
 * The backend returns the full response at once; this creates the typewriter
 * effect client-side so the chat feels live, not like a page refresh.
 * `onDone` fires when the full text has been revealed.
 */
export function useTypewriter(
  fullText: string | null,
  speed = 18,
  onDone?: () => void
): { displayed: string; isTyping: boolean } {
  const [displayed, setDisplayed] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const indexRef = useRef(0);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (!fullText) {
      setDisplayed("");
      setIsTyping(false);
      indexRef.current = 0;
      return;
    }

    setDisplayed("");
    setIsTyping(true);
    indexRef.current = 0;

    timerRef.current = setInterval(() => {
      indexRef.current += 1;
      setDisplayed(fullText.slice(0, indexRef.current));

      if (indexRef.current >= fullText.length) {
        clearInterval(timerRef.current!);
        setIsTyping(false);
        onDone?.();
      }
    }, speed);

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [fullText, speed]);

  return { displayed, isTyping };
}
