using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Windows.Forms;

internal static class Launcher
{
    // Publish a complete runtime atomically. Other versions may still be running.
    static string Install(Stream payload)
    {
        string root = Path.Combine(Environment.GetFolderPath(
            Environment.SpecialFolder.ProgramFiles), "HeySkydive");
        Directory.CreateDirectory(root);
        if ((File.GetAttributes(root) & FileAttributes.ReparsePoint) != 0)
            throw new IOException("Unexpected installation directory.");

        string version;
        using (var hash = SHA256.Create())
            version = BitConverter.ToString(hash.ComputeHash(payload)).Replace("-", "");
        string destination = Path.Combine(root, version);
        if (!Directory.Exists(destination))
        {
            string staging = Path.Combine(root, Guid.NewGuid().ToString("N"));
            payload.Position = 0;
            try
            {
                using (var archive = new ZipArchive(payload, ZipArchiveMode.Read))
                    archive.ExtractToDirectory(staging);
                try { Directory.Move(staging, destination); }
                catch (IOException) { if (!Directory.Exists(destination)) throw; }
            }
            finally
            {
                if (Directory.Exists(staging)) Directory.Delete(staging, true);
            }
        }
        return Path.Combine(destination, "HeySkydive");
    }

    [STAThread]
    static int Main(string[] args)
    {
        foreach (string arg in args)
            if (arg != "--background" && arg != "--paused" && arg != "--settings")
                return 2;
        try
        {
            string folder;
            using (var payload = Assembly.GetExecutingAssembly().GetManifestResourceStream("runtime"))
                folder = Install(payload);
            Process.Start(new ProcessStartInfo(Path.Combine(folder, "HeySkydive.exe"),
                string.Join(" ", args)) { WorkingDirectory = folder, UseShellExecute = false });
            return 0;
        }
        catch (Exception error)
        {
            string message = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "ja"
                ? "起動できません。空き容量と管理者権限を確認してください。"
                : "Cannot start HeySkydive. Check disk space and administrator permissions.";
            MessageBox.Show(message + Environment.NewLine + error.Message, "HeySkydive",
                MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
