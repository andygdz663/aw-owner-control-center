using System;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

internal static class Receiver
{
    private const string Gateway="https://aw-owner-v1-device-gateway-staging.vercel.app/api?op=v1-device-";
    private static readonly string State=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AW-OwnerCenter-V65-Receiver-Staging","receiver-v2.dpapi");
    private static readonly HttpClient Http=new(new HttpClientHandler {AllowAutoRedirect=false,UseCookies=false}) {Timeout=TimeSpan.FromSeconds(20)};
    private const uint NoUi=1;
    [StructLayout(LayoutKind.Sequential)]
    private struct Blob { public int Size; public IntPtr Data; }
    [DllImport("crypt32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
    [return:MarshalAs(UnmanagedType.Bool)]
    private static extern bool CryptProtectData(ref Blob input,string? description,IntPtr entropy,IntPtr reserved,IntPtr prompt,uint flags,out Blob output);
    [DllImport("crypt32.dll", SetLastError=true)]
    [return:MarshalAs(UnmanagedType.Bool)]
    private static extern bool CryptUnprotectData(ref Blob input,IntPtr description,IntPtr entropy,IntPtr reserved,IntPtr prompt,uint flags,out Blob output);
    [DllImport("kernel32.dll")]
    private static extern IntPtr LocalFree(IntPtr pointer);
    private static byte[] Dpapi(byte[] data,bool encrypt)
    {
        var h=GCHandle.Alloc(data,GCHandleType.Pinned);
        Blob output=default;
        try {
            var input=new Blob {Size=data.Length,Data=h.AddrOfPinnedObject()};
            var ok=encrypt?CryptProtectData(ref input,"AW Copilot V6.5 receiver",IntPtr.Zero,IntPtr.Zero,IntPtr.Zero,NoUi,out output):CryptUnprotectData(ref input,IntPtr.Zero,IntPtr.Zero,IntPtr.Zero,IntPtr.Zero,NoUi,out output);
            if(!ok||output.Size<1||output.Data==IntPtr.Zero)throw new InvalidOperationException("DPAPI_FAILED");
            var result=new byte[output.Size];
            Marshal.Copy(output.Data,result,0,result.Length);
            return result;
        } finally {
            if(output.Data!=IntPtr.Zero) {
                if(!encrypt && output.Size>0) Marshal.Copy(new byte[output.Size],0,output.Data,output.Size);
                LocalFree(output.Data);
            }
            h.Free();
        }
    }
    private static void StoreToken(string token)
    {
        var bytes=Encoding.UTF8.GetBytes(token);
        try {
            var encrypted=Dpapi(bytes,true);
            Directory.CreateDirectory(Path.GetDirectoryName(State)!);
            var tmp=State+"."+Guid.NewGuid().ToString("N")+".tmp";
            try {
                using(var f=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {f.Write(encrypted);f.Flush(true);}
                File.Move(tmp,State,false);
            } finally {if(File.Exists(tmp))File.Delete(tmp);}
        } finally {CryptographicOperations.ZeroMemory(bytes);}
    }
    private static string LoadToken()
    {
        var bytes=Dpapi(File.ReadAllBytes(State),false);
        try {
            var token=Encoding.UTF8.GetString(bytes);
            if(!Regex.IsMatch(token,@"^[A-Za-z0-9_-]{43}$"))throw new InvalidOperationException("INVALID_STORED_TOKEN");
            return token;
        } finally {CryptographicOperations.ZeroMemory(bytes);}
    }
    private static string ReadSecret()
    {
        if(Console.IsInputRedirected)throw new InvalidOperationException("INTERACTIVE_CONSOLE_REQUIRED");
        Console.Write("Owner Center one-time pairing code: ");
        var value=new StringBuilder();
        while(true) {
            var k=Console.ReadKey(true);
            if(k.Key==ConsoleKey.Enter)break;
            if(k.Key==ConsoleKey.Backspace) {if(value.Length>0)value.Length--;continue;}
            if(!char.IsControl(k.KeyChar)&&value.Length<100)value.Append(k.KeyChar);
        }
        Console.WriteLine();
        return value.ToString();
    }
    private static async Task<JsonDocument> Send(string op,object body,string? token=null)
    {
        using var req=new HttpRequestMessage(HttpMethod.Post,Gateway+op);
        req.Content=new StringContent(JsonSerializer.Serialize(body),Encoding.UTF8,"application/json");
        if(token!=null)req.Headers.Authorization=new AuthenticationHeaderValue("Bearer",token);
        using var res=await Http.SendAsync(req,HttpCompletionOption.ResponseHeadersRead);
        if(!res.IsSuccessStatusCode)throw new HttpRequestException("GATEWAY_HTTP_"+(int)res.StatusCode,null,res.StatusCode);
        if(res.Content.Headers.ContentType?.MediaType!="application/json")throw new InvalidOperationException("GATEWAY_RESPONSE_INVALID");
        using var stream=await res.Content.ReadAsStreamAsync();
        using var buffer=new MemoryStream();
        var chunk=new byte[4096]; int n;
        while((n=await stream.ReadAsync(chunk))>0) {if(buffer.Length+n>65536)throw new InvalidOperationException("GATEWAY_RESPONSE_TOO_LARGE");buffer.Write(chunk,0,n);}
        return JsonDocument.Parse(buffer.ToArray());
    }
    private static object Preflight(string? envelope)=>envelope==null?(object)new {app_version="V6.5",active_state="none"}:new {app_version="V6.5",active_envelope=envelope};
    public static async Task<int> Run(string[] args,string label,string profile,string device,string? envelope,bool current)
    {
        var mode=args.Length==0?"identity":args[0];
        if(args.Length>1){Console.Error.WriteLine("USAGE: identity | enroll | heartbeat | selftest | gateway-test");return 2;}
        try {
            if(mode=="identity"){
                Console.WriteLine(JsonSerializer.Serialize(new {label,profile_hash=profile,device_code=device,app_version="V6.5",signed_license_current=current,token_present=File.Exists(State)}));return 0;
            }
            if(mode=="selftest"){
                var plain=RandomNumberGenerator.GetBytes(32);
                var cipher=Dpapi(plain,true);var recovered=Dpapi(cipher,false);
                var pass=CryptographicOperations.FixedTimeEquals(plain,recovered)&&!CryptographicOperations.FixedTimeEquals(plain,cipher);
                CryptographicOperations.ZeroMemory(plain);CryptographicOperations.ZeroMemory(recovered);
                Console.WriteLine(pass?"DPAPI_CURRENT_USER_ROUNDTRIP_PASS":"DPAPI_FAIL");return pass?0:1;
            }
            if(mode=="gateway-test"){
                try {using var ignored=await Send("preflight",new {app_version="V6.5",active_state="none"}); Console.Error.WriteLine("UNAUTHENTICATED_PREFLIGHT_UNEXPECTEDLY_ACCEPTED");return 1;}
                catch(HttpRequestException e) when(e.StatusCode==HttpStatusCode.Unauthorized){Console.WriteLine("GATEWAY_REJECTS_UNAUTHENTICATED_PREFLIGHT");return 0;}
            }
            if(mode=="enroll"){
                using var mutex=new Mutex(false,@"Local\AW-V65-Receiver-"+profile);
                // No await while owning the thread-affine Windows mutex.
                if(!mutex.WaitOne(0)){Console.Error.WriteLine("ENROLLMENT_ALREADY_RUNNING");return 1;}
                try {
                    if(File.Exists(State)){Console.Error.WriteLine("ALREADY_ENROLLED");return 1;}
                    var code=ReadSecret();
                    if(!Regex.IsMatch(code,@"^[A-Za-z0-9_-]{32}$")){Console.Error.WriteLine("INVALID_PAIRING_CODE_FORMAT");return 1;}
                    using var r=Send("enroll",new {code,profile_hash=profile,device_code=device}).GetAwaiter().GetResult();
                    var token=r.RootElement.GetProperty("token").GetString();
                    var id=r.RootElement.GetProperty("id").GetString();
                    if(token==null||!Regex.IsMatch(token,@"^[A-Za-z0-9_-]{43}$")||!Guid.TryParse(id,out _))throw new InvalidOperationException("ENROLLMENT_RESPONSE_INVALID");
                    StoreToken(token);
                    Console.WriteLine("ENROLLED "+id);
                } finally {mutex.ReleaseMutex();}
            } else if(mode!="heartbeat") {Console.Error.WriteLine("UNKNOWN_COMMAND");return 2;}
            if(!File.Exists(State)){Console.Error.WriteLine("PAIRING_REQUIRED");return 1;}
            using var pre=await Send("preflight",Preflight(envelope),LoadToken());
            if(pre.RootElement.GetProperty("ok").ValueKind!=JsonValueKind.True)throw new InvalidOperationException("PREFLIGHT_REJECTED");
            Console.WriteLine("PREFLIGHT_ACCEPTED; no activation or license installation performed.");return 0;
        } catch(HttpRequestException e){Console.Error.WriteLine(e.StatusCode==null?"GATEWAY_UNREACHABLE":"GATEWAY_HTTP_"+(int)e.StatusCode.Value);return 1;}
          catch(OperationCanceledException){Console.Error.WriteLine("GATEWAY_TIMEOUT");return 1;}
          catch(Exception){Console.Error.WriteLine("RECEIVER_OPERATION_REJECTED");return 1;}
    }
}
