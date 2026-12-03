using System;
using System.IO;
using System.Reflection;
using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

try {
    var local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
    var app=Path.Combine(local,"AW C.Copilot Assist","App");
    var dll=Path.Combine(app,"AW-Copilot-Assist.dll");
    var exe=Path.Combine(app,"AW-Copilot-Assist.exe");
    string HashFile(string p) { using var f=File.OpenRead(p); return Convert.ToHexString(SHA256.HashData(f)); }
    if(HashFile(dll)!="64E74C3C892B71AE607F88476CFBB03A473DE85723D4B90E8E1A0887EAF652FF" ||
       HashFile(exe)!="BE55E88D47BBE8D8A1D586FFB3403575F7FC545948506F95083C4E578B57C652") throw new Exception("PACKAGE_INTEGRITY_MISMATCH");
    AssemblyLoadContext.Default.Resolving += (ctx,name)=> {
        var p=Path.Combine(app,name.Name+".dll"); return File.Exists(p)?ctx.LoadFromAssemblyPath(p):null;
    };
    var asm=AssemblyLoadContext.Default.LoadFromAssemblyPath(dll);
    var method=asm.GetType("CloserAW.DeviceIdentity",true)!.GetMethod("GetCode",BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic);
    var device=(string)(method?.Invoke(null,null) ?? throw new Exception("DEVICE_IDENTITY_UNAVAILABLE"));
    if(!Regex.IsMatch(device,@"^[A-F0-9]{5}(-[A-F0-9]{5}){4}$")) throw new Exception("INVALID_DEVICE");
    using var identity=WindowsIdentity.GetCurrent();
    var sid=identity.User?.Value ?? throw new Exception("PROFILE_UNAVAILABLE");
    var profile=Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes("AW-V65-profile-v1:"+sid))).ToLowerInvariant();
    var label=Environment.MachineName+" / "+Environment.UserName+" / V6.5";
    var file=Path.Combine(local,"AW C.Copilot","AssistV65","license.json");
    string? envelope=null;
    bool current=false;
    if(File.Exists(file)) {
        envelope=File.ReadAllText(file);
        using var env=JsonDocument.Parse(envelope);
        var payload=Convert.FromBase64String(env.RootElement.GetProperty("payload").GetString()!);
        var sig=Convert.FromBase64String(env.RootElement.GetProperty("signature").GetString()!);
        using var key=ECDsa.Create();
        key.ImportSubjectPublicKeyInfo(Convert.FromBase64String("MIGbMBAGByqGSM49AgEGBSuBBAAjA4GGAAQAIR9UEwIi/MBKyj5OX0cG6Qx31X0o5jkKn1VAqu49S4vTkB/WIVY5XcmuyJz3auR8t6WcmEngjQiD0NSS7RIFz58ACoof1+8Fw8Cv0S3eZCarnZ0u5LuTOsX1PXzvYxmUJSGx+ALaQX5wOt1Ps9XiFfEK7zZPfTa3IzJe4ORXTyftJrE="),out _);
        if(sig.Length!=132 || !key.VerifyData(payload,sig,HashAlgorithmName.SHA512,DSASignatureFormat.IeeeP1363FixedFieldConcatenation)) throw new Exception("SIGNATURE_REJECTED");
        using var pl=JsonDocument.Parse(payload);
        var p=pl.RootElement;
        var issued=p.GetProperty("issuedUtc").GetDateTimeOffset();
        var expires=p.GetProperty("expiresUtc").GetDateTimeOffset();
        var days=(expires-issued).TotalDays;
        if(p.GetProperty("product").GetString()!="AW-COPILOT-ASSIST-V6.5" || p.GetProperty("device").GetString()!=device || !(days==1||days==7||days==30) || issued>DateTimeOffset.UtcNow) throw new Exception("LICENSE_BINDING_OR_DURATION_REJECTED");
        current=DateTimeOffset.UtcNow<expires;
    }
    // The envelope is only consumed by the local PowerShell receiver, never printed by it.
    Console.WriteLine(JsonSerializer.Serialize(new {label, profile_hash=profile, device_code=device, app_version="V6.5", active_envelope=envelope, current}));
} catch(Exception) { Console.Error.WriteLine("V65_PROBE_REJECTED"); Environment.ExitCode=1; }
