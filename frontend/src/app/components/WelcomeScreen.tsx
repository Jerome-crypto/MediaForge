import { useState } from "react";
import { NavigateFn } from "../App";
import {
  Sparkles,
  Play,
  ArrowRight,
  FileText,
  Mic,
  Video,
  Image as ImageIcon,
  Zap,
  CheckCircle2,
  ShieldCheck,
  Layers,
  Globe,
  Users,
  Wand2,
  Music,
  Share2,
  Star,
  Check,
  ChevronRight,
  Radio,
  Cpu,
  Tv,
  ArrowUpRight
} from "lucide-react";

interface Props {
  navigate: NavigateFn;
}

export function WelcomeScreen({ navigate }: Props) {
  const [activeInput, setActiveInput] = useState<"video" | "audio" | "doc" | "image">("video");
  const [activeSegment, setActiveSegment] = useState<"ngo" | "schools" | "creators" | "churches" | "businesses">("ngo");

  const inputOptions = [
    { id: "video" as const, label: "Raw Video Clips", icon: Video, color: "#10B981", size: "1.2 GB" },
    { id: "audio" as const, label: "Voice Memos / Audio", icon: Mic, color: "#06B6D4", size: "45 MB" },
    { id: "doc" as const, label: "PDF Reports & Articles", icon: FileText, color: "#8B5CF6", size: "12 Pages" },
    { id: "image" as const, label: "Photo Collections", icon: ImageIcon, color: "#F59E0B", size: "24 Photos" },
  ];

  const outputPreviews = {
    video: [
      { title: "Documentary Film", type: "1080p Video", time: "4m 20s", icon: Tv, tag: "16:9 Landscape" },
      { title: "Social Reel / Shorts", type: "9:16 Vertical", time: "58s", icon: Video, tag: "TikTok & Instagram" },
      { title: "AI Podcast Episode", type: "MP3 Audio", time: "12m 30s", icon: Radio, tag: "2 Hosts Synthesized" },
      { title: "Multi-Platform Copy", type: "Social Posts", time: "Instant", icon: FileText, tag: "LinkedIn & X" },
    ],
    audio: [
      { title: "Studio Podcast", type: "Stereo Audio", time: "8m 15s", icon: Radio, tag: "Noise Reduced" },
      { title: "Subtitled Video Story", type: "1080p MP4", time: "2m 10s", icon: Video, tag: "Auto-Captioned" },
      { title: "Executive Summary", type: "Markdown / PDF", time: "Instant", icon: FileText, tag: "AI Transcript" },
      { title: "Social Audio Cards", type: "Waveform Clip", time: "45s", icon: Music, tag: "Instagram Story" },
    ],
    doc: [
      { title: "Audio Narrative", type: "Studio TTS Voice", time: "6m 00s", icon: Mic, tag: "Kokoro AI Voice" },
      { title: "Summary Video", type: "Documentary Reel", time: "1m 45s", icon: Tv, tag: "Auto B-Roll" },
      { title: "Blog & Newsletter", type: "Formatted Text", time: "Instant", icon: FileText, tag: "SEO Optimized" },
      { title: "Social Thread", type: "Multi-Card Post", time: "Instant", icon: Share2, tag: "X & LinkedIn" },
    ],
    image: [
      { title: "Visual Story Video", type: "4K Render", time: "1m 30s", icon: Video, tag: "Motion Zoom" },
      { title: "Podcast Artwork Deck", type: "HD Covers", time: "Instant", icon: ImageIcon, tag: "Auto Framed" },
      { title: "Carousel Story", type: "Instagram Deck", time: "Instant", icon: Layers, tag: "10 Slides" },
      { title: "Narrated Showcase", type: "Voiceover Video", time: "3m 10s", icon: Radio, tag: "Studio Audio" },
    ]
  };

  const useCases = {
    ngo: {
      title: "Empower Non-Profits & Impact Organizations",
      description: "Convert raw field recordings, interviews, and project PDF reports into inspiring podcasts and social documentaries for donor engagement.",
      tags: ["Impact Stories", "Donor Updates", "Field Documentaries", "Grant Summaries"],
      stat: "4.8x higher donor response with video updates"
    },
    schools: {
      title: "Engage Students with Educational Media",
      description: "Transform lecture notes, research papers, and classroom audio into bite-sized video recaps, narrated audiobooks, and revision podcasts.",
      tags: ["Course Recaps", "Research Podcasts", "Campus News", "Video Lectures"],
      stat: "85% student retention boost with audio-visual summaries"
    },
    creators: {
      title: "Supercharge Content Output 10x Faster",
      description: "Turn one long-form video or podcast into dozens of short reels, audiograms, blog posts, and scheduled tweets in minutes.",
      tags: ["YouTube Shorts", "TikTok Clips", "LinkedIn Posts", "Newsletter Audio"],
      stat: "Save 15+ hours of editing per week"
    },
    churches: {
      title: "Broadcast Sermons & Community Stories",
      description: "Turn weekly sermon recordings into inspiring podcast episodes, social media video quotes, and multi-lingual audio stories.",
      tags: ["Weekly Sermons", "Devotional Audio", "Quote Clips", "Community Stories"],
      stat: "Reach 3x more remote community members"
    },
    businesses: {
      title: "Scale Corporate & Brand Media Production",
      description: "Convert product documentation, customer webinars, and case studies into sleek promotional videos, podcasts, and social media campaigns.",
      tags: ["Case Studies", "Product Demos", "Internal Podcast", "Executive Briefs"],
      stat: "Reduce media production overhead by 70%"
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans selection:bg-emerald-500 selection:text-white">
      {/* ── Fixed Top Navigation Bar ────────────────────────────────────────── */}
      <nav className="fixed top-0 left-0 right-0 z-50 backdrop-blur-xl bg-slate-950/80 border-b border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between">
          <div className="flex items-center gap-3 cursor-pointer" onClick={() => navigate("welcome")}>
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-600 via-teal-500 to-green-400 flex items-center justify-center shadow-lg shadow-emerald-900/40 border border-emerald-400/30">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="font-extrabold text-xl tracking-tight text-white flex items-center gap-2">
                MediaForge
                <span className="text-[10px] font-semibold tracking-wider px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 uppercase">
                  v2.0 AI Engine
                </span>
              </div>
              <p className="text-xs text-slate-400 font-medium">Upload Once. Create Everywhere.</p>
            </div>
          </div>

          <div className="hidden md:flex items-center gap-8 text-sm font-medium text-slate-300">
            <a href="#features" className="hover:text-emerald-400 transition-colors">Capabilities</a>
            <a href="#pipeline" className="hover:text-emerald-400 transition-colors">AI Pipeline</a>
            <a href="#usecases" className="hover:text-emerald-400 transition-colors">Use Cases</a>
            <a href="#howitworks" className="hover:text-emerald-400 transition-colors">How It Works</a>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate("signin")}
              className="px-4 py-2.5 rounded-xl text-sm font-semibold text-slate-200 hover:text-white hover:bg-slate-800/60 transition-all border border-slate-800"
            >
              Sign In
            </button>
            <button
              onClick={() => navigate("signup")}
              className="px-5 py-2.5 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 transition-all shadow-lg shadow-emerald-900/40 hover:shadow-emerald-900/60 border border-emerald-400/30 flex items-center gap-2"
            >
              Get Started Free
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </nav>

      {/* ── Hero Section ──────────────────────────────────────────────────── */}
      <section className="relative pt-36 pb-24 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto overflow-hidden">
        {/* Ambient background glowing orbs */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-emerald-500/10 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute top-1/3 right-10 w-[400px] h-[400px] bg-teal-500/10 rounded-full blur-3xl pointer-events-none" />

        <div className="relative text-center max-w-4xl mx-auto flex flex-col items-center">
          {/* Announcement pill */}
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-slate-900/90 border border-emerald-500/30 shadow-inner mb-8 text-xs sm:text-sm font-medium text-emerald-300">
            <span className="flex h-2 w-2 rounded-full bg-emerald-400 animate-ping" />
            <span className="flex h-2 w-2 rounded-full bg-emerald-400 -ml-4" />
            <Sparkles className="w-4 h-4 text-emerald-400" />
            <span>AI-Powered Content Production Platform</span>
            <span className="text-slate-500">•</span>
            <span className="text-slate-300 hover:text-white cursor-pointer" onClick={() => navigate("signup")}>
              Try Demo →
            </span>
          </div>

          <h1 className="text-4xl sm:text-6xl lg:text-7xl font-extrabold tracking-tight text-white leading-[1.1] mb-6">
            Upload Once. <br />
            <span className="bg-gradient-to-r from-emerald-400 via-teal-300 to-green-400 bg-clip-text text-transparent">
              Create Everywhere with AI.
            </span>
          </h1>

          <p className="text-lg sm:text-xl text-slate-300 font-normal leading-relaxed max-w-2xl mb-10">
            Transform raw videos, voice memos, PDF reports, and photos into studio-quality podcasts, documentary films, social media clips, and multi-lingual narrations.
          </p>

          <div className="flex flex-col sm:flex-row items-center gap-4 w-full sm:w-auto mb-16">
            <button
              onClick={() => navigate("signup")}
              className="w-full sm:w-auto px-8 py-4 rounded-2xl text-base font-bold text-white bg-gradient-to-r from-emerald-600 via-teal-600 to-emerald-600 hover:from-emerald-500 hover:to-teal-500 transition-all shadow-xl shadow-emerald-900/50 border border-emerald-400/40 flex items-center justify-center gap-3 group"
            >
              <Zap className="w-5 h-5 fill-current text-emerald-200" />
              <span>Start Free Workspace</span>
              <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
            </button>
            <a
              href="#pipeline"
              className="w-full sm:w-auto px-8 py-4 rounded-2xl text-base font-semibold text-slate-200 bg-slate-900 hover:bg-slate-800 transition-all border border-slate-800 flex items-center justify-center gap-3"
            >
              <Play className="w-4 h-4 text-emerald-400 fill-emerald-400" />
              <span>Watch Interactive Demo</span>
            </a>
          </div>

          {/* Social Proof Metric Bar */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6 p-6 rounded-2xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-md w-full max-w-3xl">
            <div className="flex flex-col items-center">
              <span className="text-2xl sm:text-3xl font-extrabold text-white">10x</span>
              <span className="text-xs text-slate-400 font-medium">Faster Production</span>
            </div>
            <div className="flex flex-col items-center">
              <span className="text-2xl sm:text-3xl font-extrabold text-emerald-400">4K & 1080p</span>
              <span className="text-xs text-slate-400 font-medium">Multi-Format Video</span>
            </div>
            <div className="flex flex-col items-center">
              <span className="text-2xl sm:text-3xl font-extrabold text-teal-400">Studio TTS</span>
              <span className="text-xs text-slate-400 font-medium">Kokoro & Piper AI</span>
            </div>
            <div className="flex flex-col items-center">
              <span className="text-2xl sm:text-3xl font-extrabold text-white">100%</span>
              <span className="text-xs text-slate-400 font-medium">S3 Secure Storage</span>
            </div>
          </div>
        </div>
      </section>

      {/* ── Interactive Pipeline Visualizer Section ──────────────────────── */}
      <section id="pipeline" className="py-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <div className="text-center max-w-3xl mx-auto mb-12">
          <h2 className="text-xs font-bold uppercase tracking-widest text-emerald-400 mb-3">AI Synthesis Pipeline</h2>
          <p className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            Select Your Input, Watch AI Generate Your Outputs
          </p>
          <p className="text-slate-400 mt-3 text-base">
            Click any raw media format below to explore what MediaForge turns it into automatically.
          </p>
        </div>

        <div className="rounded-3xl bg-slate-900/80 border border-slate-800 p-6 sm:p-10 shadow-2xl backdrop-blur-xl">
          {/* Input selection tabs */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-10">
            {inputOptions.map((opt) => {
              const Icon = opt.icon;
              const isSelected = activeInput === opt.id;
              return (
                <button
                  key={opt.id}
                  onClick={() => setActiveInput(opt.id)}
                  className={`flex flex-col items-start p-4 rounded-2xl transition-all border text-left ${
                    isSelected
                      ? "bg-slate-800/90 border-emerald-500/50 shadow-lg shadow-emerald-950/50"
                      : "bg-slate-950/40 border-slate-800/80 hover:bg-slate-800/40"
                  }`}
                >
                  <div className="flex items-center justify-between w-full mb-3">
                    <div
                      className="w-10 h-10 rounded-xl flex items-center justify-center"
                      style={{ background: `${opt.color}20`, border: `1px solid ${opt.color}40` }}
                    >
                      <Icon className="w-5 h-5" style={{ color: opt.color }} />
                    </div>
                    {isSelected && <span className="text-xs font-semibold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-md">Selected</span>}
                  </div>
                  <span className="font-bold text-slate-100 text-sm">{opt.label}</span>
                  <span className="text-xs text-slate-400 mt-0.5">{opt.size}</span>
                </button>
              );
            })}
          </div>

          {/* AI Transformation Engine Arrow Visualizer */}
          <div className="flex items-center justify-between bg-slate-950/80 rounded-2xl p-4 mb-10 border border-slate-800/60">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center">
                <Cpu className="w-4 h-4 text-emerald-400" />
              </div>
              <div>
                <span className="text-xs font-semibold text-emerald-400 block">AI Synthesis Active</span>
                <span className="text-xs text-slate-400">FastAPI + Dramatiq Workers + Groq / Ollama</span>
              </div>
            </div>
            <div className="hidden sm:flex items-center gap-2 text-xs font-mono text-emerald-400/80">
              <span className="animate-pulse">●</span> Processing Input → Extracting Transcript → Generating Outputs
            </div>
            <button
              onClick={() => navigate("signup")}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-500/20 text-emerald-300 hover:bg-emerald-500/30 border border-emerald-500/30"
            >
              Test in Studio
            </button>
          </div>

          {/* Output Cards Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {outputPreviews[activeInput].map((out, idx) => {
              const Icon = out.icon;
              return (
                <div
                  key={idx}
                  className="group relative rounded-2xl bg-slate-950/60 border border-slate-800 p-5 hover:border-emerald-500/40 transition-all hover:-translate-y-1"
                >
                  <div className="flex items-center justify-between mb-4">
                    <div className="w-9 h-9 rounded-xl bg-slate-800 flex items-center justify-center text-emerald-400 group-hover:bg-emerald-600 group-hover:text-white transition-colors">
                      <Icon className="w-4 h-4" />
                    </div>
                    <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700">
                      {out.tag}
                    </span>
                  </div>

                  <h3 className="font-bold text-white text-base mb-1">{out.title}</h3>
                  <div className="flex items-center gap-2 text-xs text-slate-400 mb-4">
                    <span>{out.type}</span>
                    <span>•</span>
                    <span className="text-emerald-400 font-medium">{out.time}</span>
                  </div>

                  <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs text-slate-400 group-hover:text-emerald-400 transition-colors">
                    <span>Generate Asset</span>
                    <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* ── Capabilities Bento Grid ────────────────────────────────────────── */}
      <section id="features" className="py-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <div className="text-center max-w-3xl mx-auto mb-16">
          <h2 className="text-xs font-bold uppercase tracking-widest text-emerald-400 mb-3">Comprehensive Tooling</h2>
          <p className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            Built for Modern AI Content Studios
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Card 1: Video Engine */}
          <div className="md:col-span-2 rounded-3xl bg-slate-900/60 border border-slate-800 p-8 flex flex-col justify-between hover:border-slate-700 transition-all">
            <div>
              <div className="w-12 h-12 rounded-2xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-400 mb-6">
                <Video className="w-6 h-6" />
              </div>
              <h3 className="text-2xl font-bold text-white mb-3">Smart Video & Scene Studio</h3>
              <p className="text-slate-300 leading-relaxed text-sm max-w-xl">
                Automatically detect key scenes, trim clips, format aspect ratios (16:9 widescreen, 9:16 vertical shorts, 1:1 social grid), and overlay auto-generated subtitles powered by Whisper speech recognition.
              </p>
            </div>
            <div className="mt-8 flex flex-wrap gap-2">
              <span className="text-xs font-medium px-3 py-1 rounded-full bg-slate-800 text-emerald-400 border border-slate-700">FFmpeg Accelerated</span>
              <span className="text-xs font-medium px-3 py-1 rounded-full bg-slate-800 text-slate-300 border border-slate-700">Auto Subtitles</span>
              <span className="text-xs font-medium px-3 py-1 rounded-full bg-slate-800 text-slate-300 border border-slate-700">Clip Trimmer</span>
            </div>
          </div>

          {/* Card 2: Voice & Narration */}
          <div className="rounded-3xl bg-slate-900/60 border border-slate-800 p-8 flex flex-col justify-between hover:border-slate-700 transition-all">
            <div>
              <div className="w-12 h-12 rounded-2xl bg-teal-500/10 border border-teal-500/30 flex items-center justify-center text-teal-400 mb-6">
                <Mic className="w-6 h-6" />
              </div>
              <h3 className="text-2xl font-bold text-white mb-3">Voice Studio & TTS</h3>
              <p className="text-slate-300 leading-relaxed text-sm">
                Generate crystal-clear studio voiceovers using Kokoro and Piper TTS engines. Preview voices, clone custom speakers, and tune multi-speaker audio tracks.
              </p>
            </div>
            <div className="mt-8 flex flex-wrap gap-2">
              <span className="text-xs font-medium px-3 py-1 rounded-full bg-slate-800 text-teal-400 border border-slate-700">Kokoro Engine</span>
              <span className="text-xs font-medium px-3 py-1 rounded-full bg-slate-800 text-slate-300 border border-slate-700">Piper TTS</span>
            </div>
          </div>

          {/* Card 3: Podcast & Story Generator */}
          <div className="rounded-3xl bg-slate-900/60 border border-slate-800 p-8 flex flex-col justify-between hover:border-slate-700 transition-all">
            <div>
              <div className="w-12 h-12 rounded-2xl bg-purple-500/10 border border-purple-500/30 flex items-center justify-center text-purple-400 mb-6">
                <Radio className="w-6 h-6" />
              </div>
              <h3 className="text-2xl font-bold text-white mb-3">Podcast & Story Synthesizer</h3>
              <p className="text-slate-300 leading-relaxed text-sm">
                Transform plain documents, meeting logs, or interviews into engaging multi-host podcast dialogues and rich audio story scripts automatically.
              </p>
            </div>
            <div className="mt-8 flex flex-wrap gap-2">
              <span className="text-xs font-medium px-3 py-1 rounded-full bg-slate-800 text-purple-400 border border-slate-700">Multi-Host Scripting</span>
            </div>
          </div>

          {/* Card 4: Multi-Channel Publishing */}
          <div className="md:col-span-2 rounded-3xl bg-slate-900/60 border border-slate-800 p-8 flex flex-col justify-between hover:border-slate-700 transition-all">
            <div>
              <div className="w-12 h-12 rounded-2xl bg-amber-500/10 border border-amber-500/30 flex items-center justify-center text-amber-400 mb-6">
                <Share2 className="w-6 h-6" />
              </div>
              <h3 className="text-2xl font-bold text-white mb-3">Direct Social Media Publisher</h3>
              <p className="text-slate-300 leading-relaxed text-sm max-w-xl">
                Schedule and publish your generated videos, audio snippets, and post copy directly to LinkedIn, Twitter/X, Instagram, and Facebook with custom account credentials.
              </p>
            </div>
            <div className="mt-8 flex flex-wrap gap-2">
              <span className="text-xs font-medium px-3 py-1 rounded-full bg-slate-800 text-amber-400 border border-slate-700">LinkedIn OAuth</span>
              <span className="text-xs font-medium px-3 py-1 rounded-full bg-slate-800 text-slate-300 border border-slate-700">Twitter / X</span>
              <span className="text-xs font-medium px-3 py-1 rounded-full bg-slate-800 text-slate-300 border border-slate-700">Instagram</span>
            </div>
          </div>
        </div>
      </section>

      {/* ── How It Works (3 Steps) ────────────────────────────────────────── */}
      <section id="howitworks" className="py-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <div className="text-center max-w-3xl mx-auto mb-16">
          <h2 className="text-xs font-bold uppercase tracking-widest text-emerald-400 mb-3">Simplified Workflow</h2>
          <p className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            From Raw File to Published Asset in 3 Steps
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 relative">
          <div className="flex flex-col items-start p-8 rounded-3xl bg-slate-900/60 border border-slate-800 relative">
            <span className="w-10 h-10 rounded-2xl bg-emerald-500/10 text-emerald-400 font-extrabold text-lg flex items-center justify-center mb-6 border border-emerald-500/30">
              01
            </span>
            <h3 className="text-xl font-bold text-white mb-3">Upload Raw Assets</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Drag & drop video clips, audio voice notes, PDF reports, or photos into your secure S3-backed workspace storage.
            </p>
          </div>

          <div className="flex flex-col items-start p-8 rounded-3xl bg-slate-900/60 border border-slate-800 relative">
            <span className="w-10 h-10 rounded-2xl bg-teal-500/10 text-teal-400 font-extrabold text-lg flex items-center justify-center mb-6 border border-teal-500/30">
              02
            </span>
            <h3 className="text-xl font-bold text-white mb-3">AI Engine Synthesis</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Select output targets. Groq/Ollama LLMs script content while Dramatiq background workers render audio and video.
            </p>
          </div>

          <div className="flex flex-col items-start p-8 rounded-3xl bg-slate-900/60 border border-slate-800 relative">
            <span className="w-10 h-10 rounded-2xl bg-green-500/10 text-green-400 font-extrabold text-lg flex items-center justify-center mb-6 border border-green-500/30">
              03
            </span>
            <h3 className="text-xl font-bold text-white mb-3">Review & Publish</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Preview final 1080p renders or studio audio tracks, download files, or schedule direct publication to social networks.
            </p>
          </div>
        </div>
      </section>

      {/* ── Use Cases Interactive Tabs ──────────────────────────────────── */}
      <section id="usecases" className="py-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <div className="text-center max-w-3xl mx-auto mb-12">
          <h2 className="text-xs font-bold uppercase tracking-widest text-emerald-400 mb-3">Tailored Solutions</h2>
          <p className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            Empowering Storytellers Across Industries
          </p>
        </div>

        <div className="flex flex-wrap justify-center gap-3 mb-10">
          {(["ngo", "schools", "creators", "churches", "businesses"] as const).map((key) => (
            <button
              key={key}
              onClick={() => setActiveSegment(key)}
              className={`px-5 py-2.5 rounded-full text-sm font-semibold transition-all border ${
                activeSegment === key
                  ? "bg-emerald-500 text-slate-950 border-emerald-400 shadow-lg shadow-emerald-500/20"
                  : "bg-slate-900 text-slate-300 border-slate-800 hover:bg-slate-800"
              }`}
            >
              {key === "ngo" ? "NGOs & Non-Profits" : key === "schools" ? "Schools & Universities" : key === "creators" ? "Creators" : key === "churches" ? "Churches" : "Businesses"}
            </button>
          ))}
        </div>

        <div className="rounded-3xl bg-slate-900/80 border border-slate-800 p-8 sm:p-12 backdrop-blur-xl flex flex-col md:flex-row items-center justify-between gap-8">
          <div className="max-w-2xl">
            <h3 className="text-2xl sm:text-3xl font-extrabold text-white mb-4">
              {useCases[activeSegment].title}
            </h3>
            <p className="text-slate-300 text-base leading-relaxed mb-6">
              {useCases[activeSegment].description}
            </p>
            <div className="flex flex-wrap gap-2 mb-6">
              {useCases[activeSegment].tags.map((tag) => (
                <span key={tag} className="text-xs font-medium px-3 py-1.5 rounded-full bg-slate-800 text-emerald-300 border border-slate-700">
                  ✓ {tag}
                </span>
              ))}
            </div>
            <div className="inline-flex items-center gap-2 text-sm font-bold text-emerald-400 bg-emerald-500/10 px-4 py-2 rounded-xl border border-emerald-500/20">
              <Star className="w-4 h-4 fill-current text-emerald-400" />
              <span>{useCases[activeSegment].stat}</span>
            </div>
          </div>

          <button
            onClick={() => navigate("signup")}
            className="w-full md:w-auto whitespace-nowrap px-8 py-4 rounded-2xl text-base font-bold text-white bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 transition-all shadow-xl shadow-emerald-900/50 flex items-center justify-center gap-3"
          >
            <span>Create Workspace</span>
            <ArrowRight className="w-5 h-5" />
          </button>
        </div>
      </section>

      {/* ── High Impact Bottom Call To Action ───────────────────────────── */}
      <section className="py-20 px-4 sm:px-6 lg:px-8 max-w-5xl mx-auto">
        <div className="rounded-3xl bg-gradient-to-r from-emerald-950 via-slate-900 to-teal-950 border border-emerald-500/30 p-10 sm:p-16 text-center relative overflow-hidden shadow-2xl">
          <div className="absolute -top-24 -left-24 w-72 h-72 bg-emerald-500/20 rounded-full blur-3xl pointer-events-none" />
          <div className="absolute -bottom-24 -right-24 w-72 h-72 bg-teal-500/20 rounded-full blur-3xl pointer-events-none" />

          <h2 className="text-3xl sm:text-5xl font-extrabold text-white tracking-tight mb-6 relative">
            Ready to Supercharge Your Content Engine?
          </h2>
          <p className="text-slate-300 text-base sm:text-lg max-w-2xl mx-auto mb-10 relative">
            Join storytellers, creators, and organizations producing podcasts, video documentaries, and social content in minutes.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 relative">
            <button
              onClick={() => navigate("signup")}
              className="w-full sm:w-auto px-8 py-4 rounded-2xl text-base font-bold text-slate-950 bg-emerald-400 hover:bg-emerald-300 transition-all shadow-xl shadow-emerald-950 flex items-center justify-center gap-3"
            >
              <Zap className="w-5 h-5 fill-current" />
              <span>Get Started Free Today</span>
            </button>
            <button
              onClick={() => navigate("signin")}
              className="w-full sm:w-auto px-8 py-4 rounded-2xl text-base font-semibold text-slate-200 bg-slate-900/80 hover:bg-slate-800 transition-all border border-slate-700"
            >
              Sign In to Existing Account
            </button>
          </div>
        </div>
      </section>

      {/* ── Footer ────────────────────────────────────────────────────────── */}
      <footer className="py-12 border-t border-slate-900 bg-slate-950 text-slate-400 text-xs">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-6">
          <div className="flex items-center gap-3">
            <div className="w-7 h-7 rounded-lg bg-emerald-600 flex items-center justify-center text-white">
              <Sparkles className="w-4 h-4" />
            </div>
            <span className="font-bold text-white text-sm">MediaForge</span>
            <span className="text-slate-600">•</span>
            <span>Empowering storytellers everywhere</span>
          </div>

          <div className="flex items-center gap-6">
            <span>FastAPI + Vite</span>
            <span>•</span>
            <span>Dramatiq Workers</span>
            <span>•</span>
            <span>Postgres & MinIO</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
