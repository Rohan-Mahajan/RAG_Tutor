"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Slider } from "@/components/ui/slider";
import { AlertCircle } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";

export default function SettingsPage() {
  const [darkMode, setDarkMode] = useState(true);
  const [fontScale, setFontScale] = useState(100);
  const [notifications, setNotifications] = useState(true);

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="mx-auto max-w-2xl px-4 py-3">
          <h1 className="text-lg font-semibold">Settings</h1>
        </div>
      </header>

      <main className="mx-auto max-w-2xl px-4 py-6 space-y-6">
        {/* Appearance */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Appearance</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Theme */}
            <div className="flex items-center justify-between">
              <div className="flex flex-col">
                <Label>Dark Mode</Label>
                <span className="text-sm text-muted-foreground">Easier on the eyes at night</span>
              </div>
              <Switch checked={darkMode} onCheckedChange={setDarkMode} />
            </div>

            {/* Font Scale */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <Label>Font Scale</Label>
                <span className="text-sm font-mono text-muted-foreground">{fontScale}%</span>
              </div>
              <Slider
                value={[fontScale]}
                onValueChange={(values: number[]) => setFontScale(values[0])}
                max={150}
                min={80}
                step={5}
                className="py-2"
              />
            </div>
          </CardContent>
        </Card>

        {/* Notifications */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Notifications</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex flex-col">
                <Label>Browser Notifications</Label>
                <span className="text-sm text-muted-foreground">Get notified when processing completes</span>
              </div>
              <Switch checked={notifications} onCheckedChange={setNotifications} />
            </div>
          </CardContent>
        </Card>

        {/* Storage */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Storage</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg bg-muted/50 p-4">
              <div className="flex items-center justify-between">
                <span className="text-sm">Storage used</span>
                <span className="font-medium">0 MB</span>
              </div>
              <div className="mt-2 h-2 w-full rounded-full bg-muted">
                <div className="h-full w-0 rounded-full bg-primary" />
              </div>
            </div>

            <Button variant="outline" className="w-full" disabled>
              View stored documents
            </Button>
          </CardContent>
        </Card>

        {/* Account */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Account</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Button variant="destructive" className="w-full">
              Delete Account
            </Button>
            
            <Alert>
              <AlertCircle className="h-4 w-4" />
              <AlertTitle className="text-xs">Data Deletion</AlertTitle>
              <AlertDescription className="text-xs">
                Deleting your account will permanently remove all your documents and derived data.
              </AlertDescription>
            </Alert>
          </CardContent>
        </Card>

        {/* Disclaimer */}
        <div className="rounded-lg border bg-muted/30 p-4">
          <p className="text-xs text-muted-foreground">
            Study aid only. Verify against your textbook and institutional protocols. Not for clinical decisions.
          </p>
        </div>
      </main>
    </div>
  );
}