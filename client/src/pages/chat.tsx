import { useState, useRef, useEffect } from "react";
import { useMutation } from "@tanstack/react-query";
import { Send, Bot, User, ExternalLink, Loader2, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { financeApi, ChatResponse, Citation } from "@/lib/financeApi";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  agentsUsed?: string[];
  timestamp: Date;
}

function CitationCard({ citation }: { citation: Citation }) {
  return (
    <Card
      className="min-w-[240px] max-w-[280px] p-3 shrink-0"
      data-testid={`card-citation-${citation.category}`}
    >
      <div className="flex items-start justify-between gap-2 mb-1">
        <h4 className="font-medium text-sm line-clamp-1">{citation.title}</h4>
        {citation.source_url && (
          <a
            href={citation.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-muted-foreground hover:text-foreground"
          >
            <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>
      <Badge variant="secondary" className="text-xs mb-2">
        {citation.category}
      </Badge>
      <p className="text-xs text-muted-foreground line-clamp-2">
        {citation.snippet}
      </p>
    </Card>
  );
}

function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === "user";

  return (
    <div
      className={`flex ${isUser ? "justify-end" : "justify-start"} mb-4`}
      data-testid={`message-${message.role}-${message.id}`}
    >
      <div className={`flex gap-3 max-w-3xl ${isUser ? "flex-row-reverse" : ""}`}>
        <div
          className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
            isUser ? "bg-primary text-primary-foreground" : "bg-muted"
          }`}
        >
          {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
        </div>
        <div className="flex flex-col gap-2">
          <div
            className={`p-4 rounded-2xl ${
              isUser
                ? "bg-primary text-primary-foreground rounded-tr-md"
                : "bg-card border rounded-tl-md"
            }`}
          >
            <p className="whitespace-pre-wrap text-sm leading-relaxed">
              {message.content}
            </p>
          </div>
          
          {message.agentsUsed && message.agentsUsed.length > 0 && (
            <div className="flex flex-wrap gap-1">
              {message.agentsUsed.map((agent) => (
                <Badge key={agent} variant="outline" className="text-xs">
                  <Sparkles className="w-3 h-3 mr-1" />
                  {agent.replace(/_/g, " ")}
                </Badge>
              ))}
            </div>
          )}
          
          {message.citations && message.citations.length > 0 && (
            <div className="mt-2">
              <p className="text-xs text-muted-foreground mb-2">Sources:</p>
              <div className="flex gap-2 overflow-x-auto pb-2">
                {message.citations.map((citation, idx) => (
                  <CitationCard key={idx} citation={citation} />
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const chatMutation = useMutation({
    mutationFn: financeApi.chat,
    onSuccess: (data: ChatResponse) => {
      setConversationId(data.conversation_id);
      const assistantMessage: Message = {
        id: Date.now().toString(),
        role: "assistant",
        content: data.message,
        citations: data.citations,
        agentsUsed: data.agents_used,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, assistantMessage]);
    },
    onError: (error) => {
      const errorMessage: Message = {
        id: Date.now().toString(),
        role: "assistant",
        content: `I apologize, but I encountered an error: ${error.message}. Please try again.`,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    },
  });

  const handleSubmit = () => {
    if (!input.trim() || chatMutation.isPending) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: input,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");

    chatMutation.mutate({
      message: input,
      conversation_id: conversationId || undefined,
    });
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="flex flex-col h-full">
      <div className="border-b p-4">
        <h1 className="text-xl font-semibold" data-testid="text-chat-title">
          Financial Assistant
        </h1>
        <p className="text-sm text-muted-foreground">
          Ask questions about investing, portfolios, markets, and more
        </p>
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center p-8">
            <div className="w-16 h-16 rounded-full bg-muted flex items-center justify-center mb-4">
              <Bot className="w-8 h-8 text-muted-foreground" />
            </div>
            <h2 className="text-lg font-medium mb-2">
              Welcome to the AI Finance Assistant
            </h2>
            <p className="text-muted-foreground max-w-md mb-6">
              I can help you understand investing concepts, analyze portfolios,
              check market data, and plan your financial goals.
            </p>
            <div className="flex flex-wrap gap-2 justify-center max-w-lg">
              {[
                "What is dollar-cost averaging?",
                "Explain the difference between stocks and bonds",
                "How does compound interest work?",
                "What is a 401(k)?",
              ].map((suggestion) => (
                <Button
                  key={suggestion}
                  variant="outline"
                  size="sm"
                  onClick={() => setInput(suggestion)}
                  data-testid={`button-suggestion-${suggestion.slice(0, 20)}`}
                >
                  {suggestion}
                </Button>
              ))}
            </div>
          </div>
        ) : (
          <div className="max-w-4xl mx-auto">
            {messages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))}
            {chatMutation.isPending && (
              <div className="flex justify-start mb-4">
                <div className="flex gap-3">
                  <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center">
                    <Loader2 className="w-4 h-4 animate-spin" />
                  </div>
                  <div className="p-4 rounded-2xl bg-card border rounded-tl-md">
                    <p className="text-sm text-muted-foreground">Thinking...</p>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      <div className="border-t p-4 bg-background/95 backdrop-blur">
        <div className="max-w-4xl mx-auto flex gap-2">
          <Textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a financial question..."
            className="min-h-[56px] max-h-32 resize-none"
            rows={1}
            data-testid="input-chat-message"
          />
          <Button
            onClick={handleSubmit}
            disabled={!input.trim() || chatMutation.isPending}
            size="icon"
            className="h-14 w-14 shrink-0"
            data-testid="button-send-message"
          >
            {chatMutation.isPending ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <Send className="w-5 h-5" />
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}
