
import os
import sys
import subprocess
import urllib.request
import zipfile
import shutil
from pathlib import Path

ROOT = Path.cwd()
PROJECT = ROOT / "TirFarsi"
OUTPUT = ROOT / "APK_Output"

def run(command, cwd=None):
    print("\n>>>", command)
    subprocess.run(command, cwd=cwd, shell=True, check=True)

def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def main():
    print("ساخت برنامه تحلیل سازه تیر فارسی")

    if shutil.which("dotnet") is None:
        print("خطا: ابتدا .NET SDK را در Codespaces نصب کنید.")
        sys.exit(1)

    run("dotnet --version")

    run("dotnet workload install android")

    PROJECT.mkdir(exist_ok=True)
    OUTPUT.mkdir(exist_ok=True)

    write(PROJECT / "TirFarsi.csproj", """<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup>
<TargetFramework>net10.0-android</TargetFramework>
<OutputType>Exe</OutputType>
<RootNamespace>TirFarsi</RootNamespace>
<ApplicationId>com.mahdi.tirfarsi</ApplicationId>
<ApplicationVersion>1</ApplicationVersion>
<ApplicationDisplayVersion>1.0</ApplicationDisplayVersion>
<AndroidMinSdkVersion>23</AndroidMinSdkVersion>
<AndroidTargetSdkVersion>36</AndroidTargetSdkVersion>
<SupportedOSPlatformVersion>23.0</SupportedOSPlatformVersion>
<ImplicitUsings>enable</ImplicitUsings>
<Nullable>enable</Nullable>
</PropertyGroup>
</Project>""")

    write(PROJECT / "MainActivity.cs", r'''
using Android.App;
using Android.OS;
using Android.Graphics;
using Android.Views;
using Android.Widget;

namespace TirFarsi;

[Activity(Label="تحلیل سازه تیر", MainLauncher=true,
    Exported=true, Theme="@android:style/Theme.Material.Light.NoActionBar")]
public class MainActivity : Activity
{
    EditText length = null!;
    EditText load = null!;
    TextView result = null!;

    public override void OnCreate(Bundle? savedInstanceState)
    {
        base.OnCreate(savedInstanceState);

        var layout = new LinearLayout(this) {
            Orientation = Orientation.Vertical
        };
        layout.SetPadding(28, 35, 28, 20);
        layout.LayoutDirection = LayoutDirection.Rtl;

        var title = new TextView(this) {
            Text = "نرم‌افزار تحلیل سازه تیر",
            TextSize = 24,
            Gravity = GravityFlags.Center
        };
        layout.AddView(title);

        length = AddInput(layout, "طول تیر (متر)");
        load = AddInput(layout, "بار گسترده (کیلو نیوتن بر متر)");

        var button = new Button(this) { Text = "محاسبه" };
        layout.AddView(button);

        result = new TextView(this) {
            TextSize = 18,
            Gravity = GravityFlags.Center
        };
        layout.AddView(result);

        button.Click += (s,e) => Calculate();

        SetContentView(layout);
    }

    EditText AddInput(LinearLayout layout, string hint)
    {
        var input = new EditText(this) {
            Hint = hint,
            InputType = Android.Text.InputTypes.ClassNumber |
                        Android.Text.InputTypes.NumberFlagDecimal
        };
        layout.AddView(input);
        return input;
    }

    void Calculate()
    {
        if (!double.TryParse(length.Text,
            System.Globalization.NumberStyles.Float,
            System.Globalization.CultureInfo.InvariantCulture,
            out double L) ||
            !double.TryParse(load.Text,
            System.Globalization.NumberStyles.Float,
            System.Globalization.CultureInfo.InvariantCulture,
            out double q) || L <= 0)
        {
            result.Text = "لطفاً مقادیر معتبر وارد کنید.";
            return;
        }

        double moment = q * L * L / 8.0;
        double reaction = q * L / 2.0;

        result.Text =
            $"واکنش هر تکیه‌گاه: {reaction:F3} کیلونیوتن\n" +
            $"لنگر بیشینه: {moment:F3} کیلونیوتن‌متر";
    }
}
''')

    run("dotnet restore TirFarsi.csproj", cwd=PROJECT)

    run(
        "dotnet publish TirFarsi.csproj "
        "-f net10.0-android -c Release "
        "-p:AndroidPackageFormat=apk "
        "-p:AndroidBuildApplicationPackage=true",
        cwd=PROJECT
    )

    for apk in PROJECT.rglob("*.apk"):
        shutil.copy2(apk, OUTPUT / apk.name)

    files = list(OUTPUT.glob("*.apk"))

    if not files:
        raise RuntimeError("فایل APK ساخته نشد.")

    print("\nساخت با موفقیت انجام شد:")
    for file in files:
        print(file)

if __name__ == "__main__":
    main()
