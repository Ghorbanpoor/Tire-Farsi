#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TirFarsi: one-file builder for a Persian continuous-beam Android app.
Run in GitHub Codespaces with: python3 build_apk.py
Generates a .NET for Android project and publishes an ARM64 APK.
Model: Euler-Bernoulli beam elements, constant E and I, vertical translations
restrained at all supports, free rotations, and uniform downward load on spans.
"""

from __future__ import annotations
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "TirFarsiApp"
SDK_DIR = Path.home() / "Android" / "Sdk"
OUTPUT_DIR = ROOT / "APK_Output"


def run(command, *, cwd=None, env=None):
    print("\\n>>>", " ".join(map(str, command)), flush=True)
    subprocess.run(command, cwd=str(cwd) if cwd else None, env=env, check=True)


def write_file(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


CSPROJ = r"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0-android</TargetFramework>
    <OutputType>Exe</OutputType>
    <RootNamespace>TirFarsiApp</RootNamespace>
    <ApplicationId>com.mahdi.tirfarsi</ApplicationId>
    <ApplicationVersion>1</ApplicationVersion>
    <ApplicationDisplayVersion>1.0</ApplicationDisplayVersion>
    <SupportedOSPlatformVersion>23.0</SupportedOSPlatformVersion>
    <AndroidMinSdkVersion>23</AndroidMinSdkVersion>
    <AndroidTargetSdkVersion>36</AndroidTargetSdkVersion>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
</Project>
"""

PROGRAM = r"""using Android.App;
using Android.OS;
using Android.Views;
using Android.Widget;
using System.Globalization;
using System.Text;

namespace TirFarsiApp;

[Activity(Label = "تحلیل سازه تیر", MainLauncher = true, Exported = true,
    Theme = "@android:style/Theme.Material.Light.NoActionBar")]
public class MainActivity : Activity
{
    EditText spansInput = null!;
    EditText eInput = null!;
    EditText iInput = null!;
    EditText qInput = null!;
    TextView output = null!;

    public override void OnCreate(Bundle? savedInstanceState)
    {
        base.OnCreate(savedInstanceState);
        Window?.SetStatusBarColor(Android.Graphics.Color.Rgb(20, 45, 75));
        Window?.SetNavigationBarColor(Android.Graphics.Color.Rgb(20, 45, 75));

        var root = new LinearLayout(this) {
            Orientation = Orientation.Vertical,
            LayoutDirection = LayoutDirection.Rtl
        };
        root.SetPadding(Dp(18), Dp(18), Dp(18), Dp(24));
        root.SetBackgroundColor(Android.Graphics.Color.Rgb(245, 247, 250));

        var scroll = new ScrollView(this);
        var content = new LinearLayout(this) {
            Orientation = Orientation.Vertical,
            LayoutDirection = LayoutDirection.Rtl
        };

        var title = new TextView(this) {
            Text = "تحلیل سازه تیرهای پیوسته",
            TextSize = 23,
            Gravity = GravityFlags.Center,
            Typeface = Android.Graphics.Typeface.DefaultBold
        };
        title.SetTextColor(Android.Graphics.Color.Rgb(20, 45, 75));
        title.SetPadding(0, Dp(8), 0, Dp(8));
        content.AddView(title);

        var subtitle = new TextView(this) {
            Text = "روش سختی مستقیم | تحلیل خطی الاستیک",
            TextSize = 14,
            Gravity = GravityFlags.Center
        };
        subtitle.SetTextColor(Android.Graphics.Color.DarkGray);
        content.AddView(subtitle);

        spansInput = AddField(content,
            "طول دهانه‌ها به متر (با ویرگول جدا کنید)", "5,5,5");
        eInput = AddField(content,
            "مدول الاستیسیته E به کیلونیوتن بر مترمربع", "25000000");
        iInput = AddField(content,
            "ممان اینرسی I به متر به توان چهار", "0.0008");
        qInput = AddField(content,
            "بار گسترده یکنواخت q به کیلونیوتن بر متر", "20");

        var note = new TextView(this) {
            Text = "فرض‌ها: تکیه‌گاه‌ها جابه‌جایی قائم ندارند؛ دوران آزاد است؛ E و I در همه دهانه‌ها ثابت و بار در تمام دهانه‌ها یکنواخت است.",
            TextSize = 13
        };
        note.SetTextColor(Android.Graphics.Color.Rgb(75, 85, 95));
        note.SetPadding(Dp(4), Dp(8), Dp(4), Dp(8));
        content.AddView(note);

        var calculate = new Button(this) { Text = "انجام تحلیل" };
        content.AddView(calculate);
        calculate.Click += (_, _) => Analyze();

        output = new TextView(this) {
            Text = "نتایج تحلیل در این قسمت نمایش داده می‌شود.",
            TextSize = 16,
            Gravity = GravityFlags.Start
        };
        output.SetTextColor(Android.Graphics.Color.Rgb(25, 35, 45));
        output.SetPadding(Dp(12), Dp(16), Dp(12), Dp(16));
        content.AddView(output);

        var footer = new TextView(this) {
            Text = "ابزار آموزشی و محاسباتی؛ نتایج باید با محاسبات مستقل کنترل شوند.",
            TextSize = 12,
            Gravity = GravityFlags.Center
        };
        footer.SetTextColor(Android.Graphics.Color.Gray);
        content.AddView(footer);

        scroll.AddView(content);
        root.AddView(scroll);
        SetContentView(root);
    }

    int Dp(int value) =>
        (int)(value * Resources!.DisplayMetrics!.Density + 0.5f);

    EditText AddField(LinearLayout parent, string hint, string initial)
    {
        var label = new TextView(this) { Text = hint, TextSize = 14 };
        label.SetTextColor(Android.Graphics.Color.Rgb(45, 55, 65));
        label.SetPadding(Dp(2), Dp(12), Dp(2), Dp(3));
        parent.AddView(label);

        var field = new EditText(this) {
            Text = initial,
            SingleLine = true,
            TextSize = 16,
            Gravity = GravityFlags.Right,
            InputType = Android.Text.InputTypes.ClassText
        };
        field.SetPadding(Dp(10), Dp(7), Dp(10), Dp(7));
        field.SetBackgroundColor(Android.Graphics.Color.White);
        parent.AddView(field);
        return field;
    }

    static string NormalizeDigits(string value)
    {
        var sb = new StringBuilder();
        foreach (char c in value.Trim())
        {
            if (c >= '۰' && c <= '۹') sb.Append((char)('0' + c - '۰'));
            else if (c >= '٠' && c <= '٩') sb.Append((char)('0' + c - '٠'));
            else if (c == '٫') sb.Append('.');
            else if (c == '٬' || c == '،' || c == ';') sb.Append(',');
            else if (c != ' ') sb.Append(c);
        }
        return sb.ToString();
    }

    static double ParseNumber(string text, string fieldName)
    {
        string normalized = NormalizeDigits(text).Replace(',', '.');
        if (!double.TryParse(normalized, NumberStyles.Float,
            CultureInfo.InvariantCulture, out double value) ||
            double.IsNaN(value) || double.IsInfinity(value))
            throw new ArgumentException($"مقدار «{fieldName}» معتبر نیست.");
        return value;
    }

    void Analyze()
    {
        try
        {
            string lengthsText = NormalizeDigits(spansInput.Text ?? "");
            var tokens = lengthsText.Split(
                new[] { ',', '؛', ';', ' ' },
                StringSplitOptions.RemoveEmptyEntries);

            if (tokens.Length < 1 || tokens.Length > 20)
                throw new ArgumentException("تعداد دهانه‌ها باید بین ۱ تا ۲۰ باشد.");

            var lengths = tokens.Select(t =>
            {
                if (!double.TryParse(t.Replace(',', '.'),
                    NumberStyles.Float, CultureInfo.InvariantCulture, out double v)
                    || v <= 0 || double.IsInfinity(v) || double.IsNaN(v))
                    throw new ArgumentException("طول هر دهانه باید عددی مثبت باشد.");
                return v;
            }).ToArray();

            double e = ParseNumber(eInput.Text ?? "", "E");
            double inertia = ParseNumber(iInput.Text ?? "", "I");
            double q = ParseNumber(qInput.Text ?? "", "q");

            if (e <= 0 || inertia <= 0 || q < 0)
                throw new ArgumentException("E و I باید مثبت و q نباید منفی باشد.");

            output.Text = BeamAnalysis.Solve(lengths, e, inertia, q);
        }
        catch (Exception ex)
        {
            output.Text = "خطا در ورودی یا تحلیل:\\n" + ex.Message;
        }
    }
}

static class BeamAnalysis
{
    // Euler-Bernoulli beam element. DOFs: [v1, theta1, v2, theta2].
    // Vertical displacement is positive upward; entered q acts downward.
    public static string Solve(double[] lengths, double e, double inertia, double q)
    {
        int spans = lengths.Length;
        int nodes = spans + 1;
        int dofCount = 2 * nodes;
        var globalK = new double[dofCount, dofCount];
        var globalF = new double[dofCount];

        for (int element = 0; element < spans; element++)
        {
            double l = lengths[element];
            double ei = e * inertia;
            double l2 = l * l;
            double l3 = l2 * l;
            double[,] k = ElementStiffness(ei, l);
            double[] fe = { -q*l/2.0, -q*l2/12.0, -q*l/2.0, q*l2/12.0 };
            int[] map = { 2*element, 2*element+1, 2*element+2, 2*element+3 };

            for (int a = 0; a < 4; a++)
            {
                globalF[map[a]] += fe[a];
                for (int b = 0; b < 4; b++)
                    globalK[map[a], map[b]] += k[a,b];
            }
        }

        // All vertical translations are restrained; rotations are free.
        int[] free = Enumerable.Range(0, dofCount)
            .Where(d => d % 2 == 1).ToArray();
        var reducedK = new double[free.Length, free.Length];
        var reducedF = new double[free.Length];

        for (int i = 0; i < free.Length; i++)
        {
            reducedF[i] = -globalF[free[i]];
            for (int j = 0; j < free.Length; j++)
                reducedK[i,j] = globalK[free[i], free[j]];
        }

        double[] rotations = GaussianSolve(reducedK, reducedF);
        var displacement = new double[dofCount];
        for (int i = 0; i < free.Length; i++)
            displacement[free[i]] = rotations[i];

        var sb = new StringBuilder();
        sb.AppendLine("نتایج تحلیل تیر پیوسته");
        sb.AppendLine("------------------------------");
        sb.AppendLine($"تعداد دهانه‌ها: {spans}");
        sb.AppendLine($"تعداد تکیه‌گاه‌ها: {nodes}");
        sb.AppendLine($"مدول E: {e:G6} کیلونیوتن بر مترمربع");
        sb.AppendLine($"ممان اینرسی I: {inertia:G6} متر⁴");
        sb.AppendLine($"بار گسترده: {q:G6} کیلونیوتن بر متر");
        sb.AppendLine();
        sb.AppendLine("دوران گره‌ها (رادیان):");
        for (int n = 0; n < nodes; n++)
            sb.AppendLine($"تکیه‌گاه {n+1}: {displacement[2*n+1]:G8}");

        sb.AppendLine();
        sb.AppendLine("نیروهای انتهایی اعضا (علامت مطابق قرارداد عضو):");
        for (int element = 0; element < spans; element++)
        {
            double l = lengths[element];
            double l2 = l*l;
            double[,] k = ElementStiffness(e*inertia, l);
            double[] fe = { -q*l/2.0, -q*l2/12.0, -q*l/2.0, q*l2/12.0 };
            int[] map = { 2*element, 2*element+1, 2*element+2, 2*element+3 };
            double[] de = map.Select(index => displacement[index]).ToArray();
            var endForces = new double[4];

            for (int a = 0; a < 4; a++)
            {
                endForces[a] = -fe[a];
                for (int b = 0; b < 4; b++)
                    endForces[a] += k[a,b] * de[b];
            }

            sb.AppendLine($"دهانه {element+1} (طول {l:G6} متر):");
            sb.AppendLine($"  برش انتهای چپ: {endForces[0]:G8} کیلونیوتن");
            sb.AppendLine($"  لنگر انتهای چپ: {endForces[1]:G8} کیلونیوتن‌متر");
            sb.AppendLine($"  برش انتهای راست: {endForces[2]:G8} کیلونیوتن");
            sb.AppendLine($"  لنگر انتهای راست: {endForces[3]:G8} کیلونیوتن‌متر");
        }

        sb.AppendLine();
        sb.AppendLine("واکنش‌های قائم تکیه‌گاهی:");
        for (int node = 0; node < nodes; node++)
        {
            double reaction = globalF[2*node];
            for (int j = 0; j < dofCount; j++)
                reaction += globalK[2*node,j] * displacement[j];
            sb.AppendLine($"تکیه‌گاه {node+1}: {reaction:G8} کیلونیوتن");
        }

        sb.AppendLine();
        sb.AppendLine("فرض مدل: تیر اویلر-برنولی، تحلیل خطی و تکیه‌گاه‌های ساده با دوران آزاد.");
        return sb.ToString();
    }

    static double[,] ElementStiffness(double ei, double l)
    {
        double l2 = l*l, l3 = l2*l;
        return new double[,]
        {
            { 12*ei/l3,  6*ei/l2, -12*ei/l3,  6*ei/l2 },
            {  6*ei/l2,  4*ei/l,   -6*ei/l2,  2*ei/l  },
            { -12*ei/l3, -6*ei/l2, 12*ei/l3, -6*ei/l2 },
            {  6*ei/l2,  2*ei/l,   -6*ei/l2, 4*ei/l   }
        };
    }

    static double[] GaussianSolve(double[,] matrix, double[] rhs)
    {
        int n = rhs.Length;
        var a = (double[,])matrix.Clone();
        var b = (double[])rhs.Clone();

        for (int k = 0; k < n; k++)
        {
            int pivot = k;
            double max = Math.Abs(a[k,k]);
            for (int i = k+1; i < n; i++)
            {
                double candidate = Math.Abs(a[i,k]);
                if (candidate > max) { max = candidate; pivot = i; }
            }

            if (max < 1e-14)
                throw new InvalidOperationException(
                    "ماتریس سختی تکین است؛ ورودی‌ها یا شرایط تکیه‌گاهی را بررسی کنید.");

            if (pivot != k)
            {
                for (int j = k; j < n; j++)
                    (a[k,j], a[pivot,j]) = (a[pivot,j], a[k,j]);
                (b[k], b[pivot]) = (b[pivot], b[k]);
            }

            for (int i = k+1; i < n; i++)
            {
                double factor = a[i,k] / a[k,k];
                a[i,k] = 0;
                for (int j = k+1; j < n; j++)
                    a[i,j] -= factor * a[k,j];
                b[i] -= factor * b[k];
            }
        }

        var x = new double[n];
        for (int i = n-1; i >= 0; i--)
        {
            double sum = b[i];
            for (int j = i+1; j < n; j++)
                sum -= a[i,j] * x[j];
            x[i] = sum / a[i,i];
        }
        return x;
    }
}
"""


def main():
    if sys.platform != "linux":
        raise SystemExit("این اسکریپت برای محیط لینوکسی GitHub Codespaces آماده شده است.")
    if shutil.which("dotnet") is None:
        raise SystemExit("dotnet پیدا نشد؛ در Codespaces از ایمیج دارای .NET SDK استفاده کنید.")

    if shutil.which("java") is None:
        if shutil.which("apt-get") is None:
            raise SystemExit("Java 17 نصب نیست و apt-get در دسترس نیست.")
        run(["sudo", "apt-get", "update"])
        run(["sudo", "apt-get", "install", "-y", "openjdk-17-jdk"])

    env = os.environ.copy()
    env["JAVA_HOME"] = env.get("JAVA_HOME", "/usr/lib/jvm/java-17-openjdk-amd64")
    env["ANDROID_HOME"] = str(SDK_DIR)
    env["ANDROID_SDK_ROOT"] = str(SDK_DIR)
    SDK_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    write_file(PROJECT / "TirFarsiApp.csproj", CSPROJ)
    write_file(PROJECT / "MainActivity.cs", PROGRAM)

    run(["dotnet", "--info"], env=env)
    run(["dotnet", "workload", "install", "android"], env=env)

    run([
        "dotnet", "build", "TirFarsiApp.csproj",
        "-t:InstallAndroidDependencies",
        "-f", "net10.0-android",
        f"-p:AndroidSdkDirectory={SDK_DIR}",
        "-p:AcceptAndroidSDKLicenses=True",
    ], cwd=PROJECT, env=env)

    run(["dotnet", "restore", "TirFarsiApp.csproj"], cwd=PROJECT, env=env)

    run([
        "dotnet", "publish", "TirFarsiApp.csproj",
        "-f", "net10.0-android",
        "-c", "Release",
        "-r", "android-arm64",
        "-p:AndroidPackageFormats=apk",
        "-p:AndroidBuildApplicationPackage=true",
        f"-p:AndroidSdkDirectory={SDK_DIR}",
        "-o", str(OUTPUT_DIR),
    ], cwd=PROJECT, env=env)

    apks = sorted(OUTPUT_DIR.glob("*.apk"))
    if not apks:
        raise SystemExit("فرایند ساخت تمام شد اما APK پیدا نشد؛ خروجی dotnet را بررسی کنید.")
    print("\\nساخت APK با موفقیت انجام شد:")
    for apk in apks:
        print(f"{apk} ({apk.stat().st_size:,} bytes)")
    print("فایل خروجی در پوشه APK_Output قرار دارد.")


if __name__ == "__main__":
    main()
