import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import Navbar from './components/Navbar';
import Footer from './components/Footer';
import ProtectedRoute from './components/ProtectedRoute';

// Pages
import Home from './pages/Home';
import SimilarityCheck from './pages/SimilarityCheck';
import PlagiarismCheck from './pages/PlagiarismCheck';
import GrammarCheck from './pages/GrammarCheck';
import Paraphraser from './pages/Paraphraser';
import AIDetector from './pages/AIDetector';
import AIHumanizer from './pages/AIHumanizer';
import AlgorithmAnalysis from './pages/AlgorithmAnalysis';
import History from './pages/History';
import Profile from './pages/Profile';
import About from './pages/About';
import HowItWorks from './pages/HowItWorks';
import Privacy from './pages/Privacy';
import Login from './pages/Login';
import SignUp from './pages/SignUp';
import ForgotPassword from './pages/ForgotPassword';
import ResetPassword from './pages/ResetPassword';
import NotFound from './pages/NotFound';

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <div className="flex flex-col min-h-screen">
            <Navbar />
            <div className="flex-1">
              <Routes>
                {/* Home */}
                <Route path="/" element={<Home />} />

                {/* Six Dedicated Writing & DAA Tools */}
                <Route path="/similarity-check" element={<SimilarityCheck />} />
                <Route path="/plagiarism-check" element={<PlagiarismCheck />} />
                <Route path="/grammar-check" element={<GrammarCheck />} />
                <Route path="/paraphraser" element={<Paraphraser />} />
                <Route path="/ai-detector" element={<AIDetector />} />
                <Route path="/ai-humanizer" element={<AIHumanizer />} />

                {/* Additional Informational Pages */}
                <Route path="/algorithm-analysis" element={<AlgorithmAnalysis />} />
                <Route path="/about" element={<About />} />
                <Route path="/how-it-works" element={<HowItWorks />} />
                <Route path="/privacy" element={<Privacy />} />

                {/* Authenticated Pages */}
                <Route
                  path="/history"
                  element={
                    <ProtectedRoute>
                      <History />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/profile"
                  element={
                    <ProtectedRoute>
                      <Profile />
                    </ProtectedRoute>
                  }
                />

                {/* Auth Pages */}
                <Route path="/login" element={<Login />} />
                <Route path="/signup" element={<SignUp />} />
                <Route path="/forgot-password" element={<ForgotPassword />} />
                <Route path="/reset-password" element={<ResetPassword />} />

                {/* 404 Custom Page */}
                <Route path="*" element={<NotFound />} />
              </Routes>
            </div>
            <Footer />
          </div>
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
