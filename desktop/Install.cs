// Khởi động ứng dụng bằng Python nhúng và dữ liệu của đúng bản phát hành.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Media.Imaging;

namespace NhaMinh {
    internal sealed class SetupException : Exception {
        public SetupException(string message) : base(message) { }
    }

    internal static class Assets {
        public static Stream Read(string name) {
            Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
            if (s == null) throw new SetupException("Bản ứng dụng thiếu thành phần. Hãy tải lại NhaMinh.exe.");
            return s;
        }
        public static BitmapImage Image(Stream data) {
            using(data) {
                var bit = new BitmapImage();
                bit.BeginInit();
                bit.CacheOption=BitmapCacheOption.OnLoad;
                bit.StreamSource=data;
                bit.EndInit();
                bit.Freeze();
                return bit;
            }
        }
        public static string Hash(Stream src) {
            using (src) using (var sha = SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(src)).Replace("-","").ToLowerInvariant();
        }
        public static string Digest(string path) {return Hash(File.OpenRead(path));}

        public static string Piece(string folder,string relative) {
            string prefix=Path.GetFullPath(folder).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar;
            string real=Path.GetFullPath(Path.Combine(prefix,relative.Replace('/',Path.DirectorySeparatorChar)));
            if (!real.StartsWith(prefix,StringComparison.OrdinalIgnoreCase)) throw new SetupException("Thư mục giải nén không hợp lệ.");
            return real;
        }
        public static void Extract(string resource,string folder) {
            using(var zip=new ZipArchive(Read(resource), ZipArchiveMode.Read)) {
                foreach (var e in zip.Entries) {
                    string path=Piece(folder,e.FullName);
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    using (var s=e.Open()) using(var f=File.Open(path,FileMode.CreateNew,FileAccess.Write)) s.CopyTo(f);
                }
            }
        }

        // Tài nguyên tùy chọn của bản cá nhân. Bản trong Git không có trọng số.
        public static string PrepareVision(string root) {
            var assembly=Assembly.GetExecutingAssembly();
            using (var stamp=assembly.GetManifestResourceStream("vision.id")) {
                if(stamp==null) return "";
                string key=Hash(stamp).Substring(0,16);
                string folder=Piece(root,"work/scene/"+key);
                Directory.CreateDirectory(folder);
                if ((File.GetAttributes(folder)&FileAttributes.ReparsePoint)!=0)
                    throw new SetupException("Thư mục nhận diện ảnh không hợp lệ.");
                foreach (var name in new[]{"vision_model_quantized.onnx","segments.onnx","appliance.npz"}) {
                    string dest=Piece(folder,name);
                    string digest=Hash(Read(name));
                    if(!File.Exists(dest)) {
                        string stage=dest+".tmp-"+Guid.NewGuid().ToString("N");
                        try {
                            using(var s=Read(name))
                            using(var f=File.Open(stage,FileMode.CreateNew,FileAccess.Write))s.CopyTo(f);
                            if (Digest(stage)!=digest) throw new SetupException("Dữ liệu ảnh chưa trọn vẹn.");
                            File.Move(stage,dest);
                        } finally {
                            if(File.Exists(stage)) File.Delete(stage);
                        }
                    }
                    if ((File.GetAttributes(dest)&FileAttributes.ReparsePoint)!=0 || Digest(dest)!=digest)
                        throw new SetupException("Bộ nhận diện ảnh đã bị thay đổi. Hãy kiểm tra thư mục "+folder);
                }
                return key;
            }
        }
        public static bool Matches(string folder) {
            if (String.IsNullOrEmpty(folder) || !Directory.Exists(folder)) return false;
            using(var zip=new ZipArchive(Read("source.zip"), ZipArchiveMode.Read)) {
                foreach(var e in zip.Entries) {
                    string path=Piece(folder,e.FullName);
                    if (!File.Exists(path) || (File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0) return false;
                    if (e.FullName.EndsWith(".png") || e.FullName.EndsWith(".npz")) {
                        if (Digest(path)!=Hash(e.Open())) return false;
                    } else {
                        var text=File.ReadAllText(path,Encoding.UTF8).Replace("\r\n","\n");
                        using(var sr=new StreamReader(e.Open(),Encoding.UTF8))
                            if (text!=sr.ReadToEnd().Replace("\r\n","\n")) return false;
                    }
                }
                return true;
            }
        }
    }

    internal sealed class Install {
        public readonly string Root;
        public readonly string UserData;
        private readonly string cache;
        private string sceneKey="";
        public string Python { get {return Path.Combine(cache,"python.exe");} }
        public bool Configured {get{return File.Exists(Path.Combine(Root,"work","online.json"));}}
        private string ShareFile {get{return Path.Combine(Root,"work","sharing-mode.txt");}}
        public int Sharing {
            get {
                try {
                    if(!File.Exists(ShareFile))return 0;
                    string mode=File.ReadAllText(ShareFile,Encoding.UTF8).Trim();
                    return mode=="guest"?1:mode=="private"?2:0;
                } catch(IOException) {return 0;}
                catch(UnauthorizedAccessException){return 0;}
            }
        }
        public void RememberShare(int option) {
            try {
                File.WriteAllText(ShareFile,option==1?"guest":option==2?"private":"local",Encoding.UTF8);
            } catch(IOException) { }
            catch(UnauthorizedAccessException) { }
        }
        public bool HasData {get{return File.Exists(Path.Combine(Root,"work","lite","sentence_transformers_quantized.onnx"));}}

        public Install(string isolated) {
            UserData=isolated??Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"NhaMinh");
            var own=AppDomain.CurrentDomain.BaseDirectory;
            string marker=Path.Combine(UserData,"du-an.txt");
            string prior=null;
            if (isolated==null && File.Exists(marker))
                prior=File.ReadAllText(marker,Encoding.UTF8).Trim();
            if (isolated==null && Assets.Matches(own)) {
                Root=own;
            } else if (isolated==null && !String.IsNullOrEmpty(prior) && Path.IsPathRooted(prior) && !prior.StartsWith(@"\\") && Assets.Matches(prior)) {
                Root=prior;
            } else {
                Root=Path.Combine(UserData,"app-"+Assets.Hash(Assets.Read("source.zip")).Substring(0,14));
            }
            cache=Path.Combine(Root,"work","win64-"+Assets.Hash(Assets.Read("runtime.id")).Substring(0,12));
        }

        private static string NewFolder(string at) {
            string staging=at+".tmp-"+Guid.NewGuid().ToString("N");
            Directory.CreateDirectory(staging);
            return staging;
        }
        public void PrepareFiles() {
            Directory.CreateDirectory(UserData);
            if(!Directory.Exists(Root)) {
                string staging=NewFolder(Root);
                Assets.Extract("source.zip",staging);
                if(!Assets.Matches(staging)) throw new SetupException("Dữ liệu chưa trọn vẹn. Hãy mở lại ứng dụng.");
                Directory.Move(staging,Root);
            }
            if(!Assets.Matches(Root)) throw new SetupException("Dữ liệu chạy đã thay đổi. Hãy tải lại bản mới hoặc mở ở thư mục trống.");
            Directory.CreateDirectory(Path.Combine(Root,"work"));
            sceneKey=Assets.PrepareVision(Root);
            if (!Directory.Exists(cache)) {
                string staging=NewFolder(cache);
                Assets.Extract("python.zip",staging);
                using(var f=File.Create(Path.Combine(staging,"pip.whl"))) using(var s=Assets.Read("pip.whl")) s.CopyTo(f);
                File.WriteAllText(Path.Combine(staging,"python312._pth"),
                    "python312.zip\r\n.\r\npip.whl\r\naddon\r\ndeps\r\n..\\..\r\nimport site\r\n",Encoding.ASCII);
                Directory.Move(staging,cache);
            }
            if(!File.Exists(Python) || Assets.Digest(Python)!="4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a")
                throw new SetupException("Thiếu bộ chạy Python đã xác thực. Hãy kiểm tra lại bản cài.");
            if(!File.Exists(Path.Combine(cache,"python312._pth")) || !File.Exists(Path.Combine(cache,"pip.whl")))
                throw new SetupException("Bộ chạy chưa đủ tệp. Hãy kiểm tra lại bản cài.");
        }

        public void Remember() {
            if(!File.Exists(Path.Combine(Root,"evaluation.lock"))) return;
            File.WriteAllText(Path.Combine(UserData,"du-an.txt"),Root,Encoding.UTF8);
        }

        public ProcessStartInfo Command(string arguments) {
            var si=new ProcessStartInfo(Python,"-X utf8 -u "+arguments);
            si.UseShellExecute=false;
            si.CreateNoWindow=true;
            si.WorkingDirectory=Root;
            si.RedirectStandardOutput=true;
            si.StandardOutputEncoding=Encoding.UTF8;
            si.RedirectStandardError=true;
            si.StandardErrorEncoding=Encoding.UTF8;
            si.RedirectStandardInput=true;
            foreach(var name in new []{"PYTHONHOME","PYTHONPATH","RAG_API_URL","RAG_API_KEY","RAG_LLM","RAG_INDEX","RAG_PORT","RAG_VIEW","RAG_MODEL"}) si.EnvironmentVariables.Remove(name);
            si.EnvironmentVariables.Remove("RAG_SCENE_KEY");
            if (sceneKey.Length>0) si.EnvironmentVariables["RAG_SCENE_KEY"]=sceneKey;
            si.EnvironmentVariables["GRADIO_ANALYTICS_ENABLED"]="False";
            si.EnvironmentVariables["ANONYMIZED_TELEMETRY"]="False";
            si.EnvironmentVariables["PYTHONUTF8"]="1";
            return si;
        }
        public void Dependencies(bool extra,CancellationToken token,Action<string> say) {
            string dest=Path.Combine(cache,extra?"addon":"deps");
            if (File.Exists(Path.Combine(dest,".ready"))) return;
            token.ThrowIfCancellationRequested();
            string staging=NewFolder(dest);
            try {
                InstallPackages(extra,staging,token,say);
                token.ThrowIfCancellationRequested();
                File.WriteAllText(Path.Combine(staging,".ready"),"1");
                Directory.Move(staging,dest);
            } finally {
                // Chỉ dọn thư mục tạm do lần cài này vừa tạo.
                if (Path.GetDirectoryName(staging)==Path.GetFullPath(cache) && staging.StartsWith(dest+".tmp-",StringComparison.OrdinalIgnoreCase) && Directory.Exists(staging)) {
                    try {
                        if((File.GetAttributes(staging)&FileAttributes.ReparsePoint)==0)Directory.Delete(staging,true);
                    } catch(IOException) { } catch(UnauthorizedAccessException) { }
                }
            }
        }

        void InstallPackages(bool extra,string staging,CancellationToken token,Action<string> say) {
            string req=extra ? "requirements-gguf.lock" : "requirements-win64.lock";
            string label=extra ? "Đang cài bộ chạy Qwen trực tiếp" : "Lần đầu mở, đang cài thư viện";
            say(label+"…");
            string args="-m pip --isolated install --disable-pip-version-check --no-warn-script-location --no-compile --target \""+staging+
                "\" --only-binary=:all: --no-deps --require-hashes --timeout 90 --retries 2 -r \"desktop\\"+req+"\"";
            using(var p=new Process()) {
                p.StartInfo=Command(args);
                int received=0;
                p.OutputDataReceived+=(s,e)=>{
                    if(e.Data==null) return;
                    if(e.Data.StartsWith("Collecting ") && ++received%5==0) say(label+" · "+received+" gói");
                    if(e.Data.StartsWith("Installing collected packages:")) say("Đang hoàn tất cài đặt các gói đã xác thực…");
                };
                p.ErrorDataReceived+=(s,e)=>{};
                p.Start();
                p.BeginOutputReadLine();
                p.BeginErrorReadLine();
                while(!p.WaitForExit(200)) if(token.IsCancellationRequested) {
                    try { p.Kill(); } catch(InvalidOperationException) {}
                    p.WaitForExit();
                    token.ThrowIfCancellationRequested();
                }
                p.WaitForExit();
                if(p.ExitCode!=0) throw new SetupException("Chưa cài xong thư viện. Kiểm tra Internet, dung lượng trống rồi nhấn Chạy lại.");
            }
        }
    }
}
