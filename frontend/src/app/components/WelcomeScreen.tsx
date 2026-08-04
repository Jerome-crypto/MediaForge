import { useState } from "react";
import { NavigateFn } from "../App";
import {
  ArrowRight,
  FileText,
  Mic,
  Video,
  Image as ImageIcon,
  CheckCircle2,
  Share2,
  Radio,
  Tv,
  Layers,
  FolderOpen
} from "lucide-react";

interface Props {
  navigate: NavigateFn;
}

export function WelcomeScreen({ navigate }: Props) {
  const [activeTab, setActiveTab] = useState<"video" | "audio" | "doc" | "image">("video");
  const [activeSegment, setActiveSegment] = useState<"ngo" | "schools" | "creators" | "churches" | "businesses">("ngo");

  const mediaTabs = [
    { id: "video" as const, label: "Video Footage", icon: Video },
    { id: "audio" as const, label: "Audio & Voice", icon: Mic },
    { id: "doc" as const, label: "Documents & Notes", icon: FileText },
    { id: "image" as const, label: "Photo Collections", icon: ImageIcon },
  ];

  const workflowOutputs = {
    video: [
      { title: "Documentary Edit", desc: "Full-length 1080p formatted video", format: "16:9 Landscape", time: "4m 20s" },
      { title: "Social Video Reel", desc: "Vertical clip with auto-captions", format: "9:16 Vertical", time: "58s" },
      { title: "Audio Podcast Episode", desc: "Extracted audio track with noise reduction", format: "MP3 Audio", time: "12m 30s" },
      { title: "Social Campaign Copy", desc: "Formatted text posts for multi-platform sharing", format: "Text & Captions", time: "Instant" },
    ],
    audio: [
      { title: "Studio Podcast", desc: "Cleaned stereo audio track", format: "WAV / MP3", time: "8m 15s" },
      { title: "Subtitled Video Story", desc: "Audio overlaid with visual captions", format: "1080p MP4", time: "2m 10s" },
      { title: "Full Transcript & Notes", desc: "Structured text export with timestamps", format: "PDF / Doc", time: "Instant" },
      { title: "Social Audiogram", desc: "Short waveform clip for social channels", format: "Square 1:1", time: "45s" },
    ],
    doc: [
      { title: "Audio Narration", desc: "Natural studio voiceover from document text", format: "MP3 Audio", time: "6m 00s" },
      { title: "Video Overview", desc: "Summarized video recap from report highlights", format: "1080p MP4", time: "1m 45s" },
      { title: "Formatted Article", desc: "Clean blog post and newsletter draft", format: "Markdown", time: "Instant" },
      { title: "Multi-Slide Thread", desc: "Key takeaways formatted for social feeds", format: "Text Deck", time: "Instant" },
    ],
    image: [
      { title: "Motion Story Video", desc: "Smooth pan and zoom photo slideshow", format: "4K Video", time: "1m 30s" },
      { title: "Cover Image Deck", desc: "Framed graphics for podcasts and posts", format: "PNG Pack", time: "Instant" },
      { title: "Carousel Post", desc: "Multi-slide social media presentation", format: "Instagram / LinkedIn", time: "Instant" },
      { title: "Narrated Photo Tour", desc: "Photos paired with audio commentary", format: "1080p MP4", time: "3m 10s" },
    ]
  };

  const useCases = {
    ngo: {
      title: "Non-Profits & Community Organizations",
      description: "Convert field recordings, interview notes, and project reports into engaging podcasts, donor updates, and social videos.",
      tags: ["Impact Reports", "Donor Updates", "Field Documentaries", "Grant Summaries"]
    },
    schools: {
      title: "Schools & Educational Institutions",
      description: "Turn lecture recordings, lesson plans, and research papers into narrated audiobooks, video recaps, and study materials.",
      tags: ["Course Recaps", "Research Podcasts", "Campus News", "Lecture Shorts"]
    },
    creators: {
      title: "Independent Content Creators",
      description: "Repurpose long-form video or audio recordings into multiple short clips, audiograms, transcripts, and social posts.",
      tags: ["YouTube Shorts", "TikTok Clips", "LinkedIn Articles", "Newsletter Drafts"]
    },
    churches: {
      title: "Churches & Community Groups",
      description: "Turn weekly sermon recordings and teachings into podcast episodes, video highlights, and community updates.",
      tags: ["Sermon Podcasts", "Devotional Audio", "Video Highlights", "Community Posts"]
    },
    businesses: {
      title: "Teams & Enterprise Organizations",
      description: "Transform customer webinars, product docs, and internal meetings into professional video updates and executive briefs.",
      tags: ["Case Studies", "Product Demos", "Internal Updates", "Executive Briefings"]
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans selection:bg-slate-800 selection:text-white">
      {/* ── Top Navigation Bar ────────────────────────────────────────────── */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-slate-950/90 border-b border-slate-800/80 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3 cursor-pointer" onClick={() => navigate("welcome")}>
            <div className="w-8 h-8 rounded-lg bg-emerald-700 flex items-center justify-center text-white">
              <FolderOpen className="w-4 h-4" />
            </div>
            <span className="font-bold text-lg text-white tracking-tight">MediaForge</span>
          </div>

          <div className="hidden md:flex items-center gap-8 text-sm text-slate-300 font-medium">
            <a href="#workflows" className="hover:text-white transition-colors">Workflows</a>
            <a href="#features" className="hover:text-white transition-colors">Capabilities</a>
            <a href="#usecases" className="hover:text-white transition-colors">Use Cases</a>
            <a href="#howitworks" className="hover:text-white transition-colors">How It Works</a>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate("signin")}
              className="px-4 py-2 rounded-lg text-sm font-medium text-slate-300 hover:text-white hover:bg-slate-900 transition-colors border border-slate-800"
            >
              Sign In
            </button>
            <button
              onClick={() => navigate("signup")}
              className="px-4 py-2 rounded-lg text-sm font-semibold text-white bg-emerald-700 hover:bg-emerald-600 transition-colors flex items-center gap-2"
            >
              <span>Get Started</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </nav>

      {/* ── Hero Section ──────────────────────────────────────────────────── */}
      <section className="pt-32 pb-20 px-4 sm:px-6 lg:px-8 max-w-5xl mx-auto text-center">
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-slate-900 border border-slate-800 text-xs font-medium text-slate-300 mb-6">
          <span className="w-2 h-2 rounded-full bg-emerald-500" />
          <span>Media Production & Content Repurposing Platform</span>
        </div>

        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white leading-tight mb-6">
          Turn Raw Media Into <br />
          <span className="text-emerald-500">Ready-to-Publish Content</span>
        </h1>

        <p className="text-lg text-slate-400 font-normal leading-relaxed max-w-2xl mx-auto mb-10">
          Upload video recordings, voice memos, documents, and photos. MediaForge formats them into podcasts, video clips, transcripts, and social media posts in minutes.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-16">
          <button
            onClick={() => navigate("signup")}
            className="w-full sm:w-auto px-7 py-3.5 rounded-xl text-base font-semibold text-white bg-emerald-700 hover:bg-emerald-600 transition-colors shadow-lg flex items-center justify-center gap-2"
          >
            <span>Create Free Account</span>
            <ArrowRight className="w-4 h-4" />
          </button>
          <button
            onClick={() => navigate("signin")}
            className="w-full sm:w-auto px-7 py-3.5 rounded-xl text-base font-medium text-slate-300 bg-slate-900 hover:bg-slate-800 transition-colors border border-slate-800"
          >
            Sign In to Workspace
          </button>
        </div>

        {/* Clean Metrics Summary */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 p-6 rounded-2xl bg-slate-900/60 border border-slate-800 text-left">
          <div>
            <span className="text-xl font-bold text-white block">Multi-Format</span>
            <span className="text-xs text-slate-400">16:9, 9:16 & 1:1 Video</span>
          </div>
          <div>
            <span className="text-xl font-bold text-white block">Studio Voice</span>
            <span className="text-xs text-slate-400">Kokoro & Piper Audio</span>
          </div>
          <div>
            <span className="text-xl font-bold text-white block">Speech Engine</span>
            <span className="text-xs text-slate-400">Whisper Auto-Captions</span>
          </div>
          <div>
            <span className="text-xl font-bold text-white block">Direct Publish</span>
            <span className="text-xs text-slate-400">LinkedIn & X Integration</span>
          </div>
        </div>
      </section>

      {/* ── Workflows Product Preview Section ─────────────────────────────── */}
      <section id="workflows" className="py-16 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <h2 className="text-xs font-bold uppercase tracking-wider text-emerald-500 mb-2">Content Production</h2>
          <p className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            See What Your Media Turns Into
          </p>
        </div>

        <div className="rounded-2xl bg-slate-900 border border-slate-800 p-6 sm:p-8">
          {/* Media input selection tabs */}
          <div className="flex flex-wrap gap-2 mb-8 border-b border-slate-800 pb-4">
            {mediaTabs.map((tab) => {
              const Icon = tab.icon;
              const isSelected = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`px-4 py-2.5 rounded-lg text-sm font-medium flex items-center gap-2.5 transition-colors ${
                    isSelected
                      ? "bg-emerald-700 text-white"
                      : "bg-slate-950 text-slate-400 hover:bg-slate-800 hover:text-slate-200"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>

          {/* Workflow Outputs Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {workflowOutputs[activeTab].map((out, idx) => (
              <div
                key={idx}
                className="p-5 rounded-xl bg-slate-950 border border-slate-800 flex flex-col justify-between"
              >
                <div>
                  <span className="text-[10px] font-semibold uppercase tracking-wider text-emerald-400 bg-emerald-950 px-2 py-0.5 rounded border border-emerald-800/60 inline-block mb-3">
                    {out.format}
                  </span>
                  <h3 className="font-bold text-white text-base mb-1.5">{out.title}</h3>
                  <p className="text-xs text-slate-400 leading-relaxed mb-4">{out.desc}</p>
                </div>
                <div className="pt-3 border-t border-slate-900 flex items-center justify-between text-xs text-slate-400">
                  <span>Processing Time</span>
                  <span className="font-medium text-slate-200">{out.time}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Core Capabilities Grid ────────────────────────────────────────── */}
      <section id="features" className="py-16 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-xs font-bold uppercase tracking-wider text-emerald-500 mb-2">Platform Features</h2>
          <p className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Built for Efficient Media Management
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="p-7 rounded-2xl bg-slate-900 border border-slate-800">
            <div className="w-10 h-10 rounded-lg bg-emerald-950 border border-emerald-800 flex items-center justify-center text-emerald-400 mb-5">
              <Video className="w-5 h-5" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Automated Video & Clip Formatting</h3>
            <p className="text-slate-400 text-sm leading-relaxed mb-4">
              Trim video footage, detect key scenes, and convert aspect ratios for widescreen (16:9), vertical social reels (9:16), or square feeds (1:1) with automatic subtitle burning.
            </p>
            <div className="flex flex-wrap gap-2 text-xs text-slate-400">
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">FFmpeg Video Engine</span>
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Whisper Subtitles</span>
            </div>
          </div>

          <div className="p-7 rounded-2xl bg-slate-900 border border-slate-800">
            <div className="w-10 h-10 rounded-lg bg-emerald-950 border border-emerald-800 flex items-center justify-center text-emerald-400 mb-5">
              <Mic className="w-5 h-5" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Voice Studio & Audio Narration</h3>
            <p className="text-slate-400 text-sm leading-relaxed mb-4">
              Generate clear studio narration from written scripts using embedded Kokoro and Piper TTS voice models. Preview voices and manage multi-speaker audio tracks.
            </p>
            <div className="flex flex-wrap gap-2 text-xs text-slate-400">
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Kokoro Engine</span>
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Piper TTS</span>
            </div>
          </div>

          <div className="p-7 rounded-2xl bg-slate-900 border border-slate-800">
            <div className="w-10 h-10 rounded-lg bg-emerald-950 border border-emerald-800 flex items-center justify-center text-emerald-400 mb-5">
              <Radio className="w-5 h-5" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Podcast & Script Synthesizer</h3>
            <p className="text-slate-400 text-sm leading-relaxed mb-4">
              Turn long meeting notes, reports, or field interviews into structured multi-host podcast dialogues and audio summaries ready for distribution.
            </p>
            <div className="flex flex-wrap gap-2 text-xs text-slate-400">
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Multi-Host Scripts</span>
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Audio Export</span>
            </div>
          </div>

          <div className="p-7 rounded-2xl bg-slate-900 border border-slate-800">
            <div className="w-10 h-10 rounded-lg bg-emerald-950 border border-emerald-800 flex items-center justify-center text-emerald-400 mb-5">
              <Share2 className="w-5 h-5" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Direct Social Media Publishing</h3>
            <p className="text-slate-400 text-sm leading-relaxed mb-4">
              Connect social developer accounts to schedule and publish generated video clips, audio cards, and post copy directly to LinkedIn, Twitter/X, and Instagram.
            </p>
            <div className="flex flex-wrap gap-2 text-xs text-slate-400">
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">LinkedIn OAuth</span>
              <span className="px-2.5 py-1 rounded bg-slate-950 border border-slate-800">Twitter / X</span>
            </div>
          </div>
        </div>
      </section>

      {/* ── How It Works (3 Simple Steps) ─────────────────────────────────── */}
      <section id="howitworks" className="py-16 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-xs font-bold uppercase tracking-wider text-emerald-500 mb-2">Simple Process</h2>
          <p className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            How MediaForge Works
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-xs font-bold text-emerald-400 bg-emerald-950 px-2.5 py-1 rounded border border-emerald-800 inline-block mb-4">
              Step 01
            </span>
            <h3 className="text-lg font-bold text-white mb-2">Upload Raw Files</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Upload your raw video clips, field audio recordings, PDF reports, or photo sets into your workspace.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-xs font-bold text-emerald-400 bg-emerald-950 px-2.5 py-1 rounded border border-emerald-800 inline-block mb-4">
              Step 02
            </span>
            <h3 className="text-lg font-bold text-white mb-2">Select Output Format</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Choose your target format (Podcast, Video Clip, Audio Story, or Social Post) and customize voice and aspect ratio settings.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800">
            <span className="text-xs font-bold text-emerald-400 bg-emerald-950 px-2.5 py-1 rounded border border-emerald-800 inline-block mb-4">
              Step 03
            </span>
            <h3 className="text-lg font-bold text-white mb-2">Review & Publish</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Preview your generated 1080p video or audio tracks, download files, or publish directly to social networks.
            </p>
          </div>
        </div>
      </section>

      {/* ── Industry Use Cases ────────────────────────────────────────────── */}
      <section id="usecases" className="py-16 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <h2 className="text-xs font-bold uppercase tracking-wider text-emerald-500 mb-2">Solutions</h2>
          <p className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Designed for Practical Workflows
          </p>
        </div>

        <div className="flex flex-wrap justify-center gap-2 mb-8">
          {(["ngo", "schools", "creators", "churches", "businesses"] as const).map((key) => (
            <button
              key={key}
              onClick={() => setActiveSegment(key)}
              className={`px-4 py-2 rounded-lg text-xs font-semibold transition-colors ${
                activeSegment === key
                  ? "bg-emerald-700 text-white"
                  : "bg-slate-900 text-slate-400 hover:text-slate-200 border border-slate-800"
              }`}
            >
              {key === "ngo" ? "NGOs & Non-Profits" : key === "schools" ? "Schools" : key === "creators" ? "Creators" : key === "churches" ? "Churches" : "Businesses"}
            </button>
          ))}
        </div>

        <div className="p-8 rounded-2xl bg-slate-900 border border-slate-800 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div className="max-w-2xl">
            <h3 className="text-xl font-bold text-white mb-2">{useCases[activeSegment].title}</h3>
            <p className="text-slate-300 text-sm leading-relaxed mb-4">{useCases[activeSegment].description}</p>
            <div className="flex flex-wrap gap-2">
              {useCases[activeSegment].tags.map((tag) => (
                <span key={tag} className="text-xs text-emerald-300 bg-emerald-950 px-2.5 py-1 rounded border border-emerald-800">
                  ✓ {tag}
                </span>
              ))}
            </div>
          </div>

          <button
            onClick={() => navigate("signup")}
            className="whitespace-nowrap px-6 py-3 rounded-xl text-sm font-semibold text-white bg-emerald-700 hover:bg-emerald-600 transition-colors flex items-center gap-2"
          >
            <span>Start Workspace</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </section>

      {/* ── Footer ────────────────────────────────────────────────────────── */}
      <footer className="py-8 border-t border-slate-900 bg-slate-950 text-slate-500 text-xs">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <FolderOpen className="w-4 h-4 text-emerald-600" />
            <span className="font-bold text-white text-sm">MediaForge</span>
            <span>— Media Production Platform</span>
          </div>

          <div className="flex items-center gap-4 text-slate-400">
            <span>FastAPI Backend</span>
            <span>•</span>
            <span>React Frontend</span>
            <span>•</span>
            <span>Postgres & MinIO Storage</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
