// Bảng điều khiển WPF của Nhà Mình. Các thao tác quản lý chỉ có trên máy chạy app.
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Shapes;
using System.Windows.Threading;
using Path=System.IO.Path;

[assembly:AssemblyTitle("Nhà Mình")]
[assembly:AssemblyDescription("Trợ lý thiết bị gia dụng tiếng Việt")]
[assembly:AssemblyProduct("Nhà Mình")]
[assembly:AssemblyVersion("2.0.0.0")]

namespace NhaMinh {
    internal sealed class Controller {
        readonly Install app;
        public readonly Window View;
        readonly ComboBox mode;
        readonly CheckBox dense;
        readonly ComboBox remote;
        Window enlarged;
        public string ExportQR;
        bool reconnect;
        int LinkOption { get{return remote.SelectedIndex;} }
        readonly Button run,stop;
        readonly bool testing;
        bool busy,active,ending,closing,suppress,linkPending,failed;
        string local="",online="",lastError="",lastWarning="";
        CancellationTokenSource pending;
        Process worker;
        readonly DispatcherTimer resetCopy=new DispatcherTimer { Interval=TimeSpan.FromSeconds(2) };
        public event Action Ready;
        public event Action Finished;
        public string Result {get{return lastError;}}
        public string CurrentUrl {get{return local;}}

        T Get<T>(string id) where T:FrameworkElement {
            T item=View.FindName(id) as T;
            if(item==null) throw new SetupException("Thiếu thành phần giao diện "+id+".");
            return item;
        }
        static SolidColorBrush ColorOf(string hex) {
            return new SolidColorBrush((Color)ColorConverter.ConvertFromString(hex));
        }
        void Text(string id,string value) {Get<TextBlock>(id).Text=value;}
        void Detail(string value,bool bad=false) {
            Text("Detail",value);
            Get<TextBlock>("Detail").Foreground=ColorOf(bad?"#A33546":"#575B77");
        }
        void Badge(string word,int flag) {
            string[] bg={"#EAEAF2","#EAE5FF","#DDF5EC","#FBE6EB"};
            string[] ink={"#5E5D72","#5441BC","#10725C","#A52E47"};
            Text("State",word);
            Get<Border>("Badge").Background=ColorOf(bg[flag]);
            Get<Ellipse>("Lamp").Fill=ColorOf(ink[flag]);
            Get<TextBlock>("State").Foreground=ColorOf(ink[flag]);
            Get<ProgressBar>("BusyBar").Visibility=flag==1 ? Visibility.Visible : Visibility.Collapsed;
        }
        string Mode {get{return (string)((ComboBoxItem)mode.SelectedItem).Tag;}}
        bool Full { get{return Mode=="lmstudio"&&dense.IsChecked==true;} }
        string StartText {get{return failed?"Chạy lại":Full?"Chạy đầy đủ":"Khởi chạy";}}
        void Switch(int value) {
            suppress=true;
            remote.SelectedIndex=value;
            suppress=false;
        }
        public Controller(Install config,bool test) {
            app=config;
            testing=test;
            using(var x=Assets.Read("window.xaml")) View=(Window)XamlReader.Load(x);
            View.Icon=Assets.Image(Assets.Read("logo.png"));
            Get<Image>("Logo").Source=View.Icon;
            Get<Image>("Art").Source=Assets.Image(Assets.Read("mascot.png"));
            View.Height=Math.Min(598,SystemParameters.WorkArea.Height-24);
            mode=Get<ComboBox>("Mode");
            dense=Get<CheckBox>("Dense");
            remote=Get<ComboBox>("Remote");
            run=Get<Button>("Start");
            stop=Get<Button>("Stop");
            Switch(test?0:config.Sharing);
            if(test) {mode.SelectedIndex=1;dense.IsChecked=false;}
            mode.SelectionChanged+=(s,e)=> {
                if(busy)return;
                dense.IsChecked=Mode!="none";
                if(Mode!="lmstudio"&&LinkOption==2)Switch(0);
                UpdateOptions();
            };
            dense.Click+=(s,e)=>UpdateOptions();
            remote.SelectionChanged+=(s,e)=>ToggleShare();
            Get<Button>("EndLink").Click+=(s,e)=>remote.SelectedIndex=0;
            Get<Button>("Zoom").Click+=(s,e)=>BigCode();
            run.Click+=(s,e)=>{if(active) OpenInEdge(local);else Start();};
            stop.Click+=(s,e)=>Stop();
            Get<Button>("Login").Click+=(s,e)=>{
                if(!active||ending||linkPending||Mode!="lmstudio")return;
                Get<Button>("Login").Visibility=Visibility.Collapsed;
                Text("RemoteHint","Hoàn tất đăng nhập trên trình duyệt để mở web riêng.");
                Switch(2);
                linkPending=true;
                remote.IsEnabled=false;
                Send("login");
            };
            Get<Button>("Copy").Click+=(s,e)=>{
                if(online.Length==0)return;
                try {
                    Clipboard.SetText(online);
                    Get<Button>("Copy").Content="Đã chép";
                    resetCopy.Stop();
                    resetCopy.Start();
                } catch(System.Runtime.InteropServices.COMException) {
                    Detail("Chưa sao chép được. Bạn có thể quét mã QR.",true);
                }
            };
            resetCopy.Tick+=(s,e)=>{Get<Button>("Copy").Content="Sao chép link";resetCopy.Stop();};
            Get<Button>("OpenLink").Click+=(s,e)=>OpenInEdge(online);
            View.Closing+=(s,e)=>{
                if(!busy)return;
                e.Cancel=true;
                closing=true;
                Stop();
            };
            UpdateOptions();
        }

        void UpdateOptions() {
            string hint="Đọc ảnh và chọn nguồn bằng Qwen3-VL.";
            if(Mode=="none")hint="Tra mã và đọc ảnh, không cần mô hình lớn.";
            if(Mode=="gguf")hint="Chạy bằng Vulkan. Lần đầu tải khoảng 3 GB.";
            if(Mode=="ollama")hint="Dùng qwen3-vl:4b có sẵn trong Ollama.";
            Text("ModelHint",hint);
            Text("DenseHint",dense.IsChecked==true ? (app.HasData?"Kết hợp BGE-M3 với tìm kiếm từ khóa.":"Dùng BGE-M3. Lần đầu tải khoảng 587 MB.") : "Tra mã và dùng từ khóa BM25 trên máy.");
            ((ComboBoxItem)remote.Items[2]).IsEnabled=Mode=="lmstudio";
            remote.IsEnabled=(!busy||active)&&!linkPending&&!ending;
            if(!active)Text("RemoteHint",LinkOption==1?"Ai có link đều chat được, không cần đăng nhập.":LinkOption==2?"Đăng nhập Microsoft trên từng thiết bị.":"Chọn Link khách để hiện mã QR và dùng qua 4G.");
            if(!busy)run.Content=StartText;
        }
        void BigCode() {
            ImageSource data=Get<Image>("Qr").Source;
            if(data==null||String.IsNullOrEmpty(online))return;
            if(enlarged!=null){enlarged.Activate();return;}
            var original=(BitmapSource)data;
            double side=Math.Min(original.PixelWidth,Math.Max(224,SystemParameters.WorkArea.Height-210));
            var img=new Image{Source=data,Width=side,Height=side,Margin=new Thickness(0,5,0,0)};
            RenderOptions.SetBitmapScalingMode(img,BitmapScalingMode.NearestNeighbor);
            var layout=new StackPanel{Margin=new Thickness(20)};
            layout.Children.Add(new TextBlock{Text="Quét mã để mở Nhà Mình",Foreground=ColorOf("#272343"),FontSize=21,FontWeight=FontWeights.SemiBold,HorizontalAlignment=HorizontalAlignment.Center});
            layout.Children.Add(img);
            layout.Children.Add(new TextBlock{Text=LinkOption==1?(online.Contains(".devtunnels.ms/")?"Bấm Continue nếu được hỏi. Không cần đăng nhập.":"Ai có mã này đều có thể chat trong phiên."):"Đăng nhập bằng tài khoản chủ đường dẫn.",Foreground=ColorOf("#514B70"),HorizontalAlignment=HorizontalAlignment.Center,FontSize=14});
            var save=new Button{Content="Lưu ảnh QR",Margin=new Thickness(0,14,0,0),Padding=new Thickness(14,8,14,8),FontSize=15,Style=(Style)View.FindResource(typeof(Button)),HorizontalAlignment=HorizontalAlignment.Center};
            save.Click+=(s,e)=>{
                if(online.Length==0)return;
                var dialog=new Microsoft.Win32.SaveFileDialog {Title="Lưu ảnh QR của phiên này",FileName="Nha-Minh-QR.png",DefaultExt=".png",Filter="Ảnh PNG (*.png)|*.png",OverwritePrompt=true};
                if(dialog.ShowDialog(enlarged)==true && online.Length>0) {
                    if(SaveCode(dialog.FileName,FileMode.Create))save.Content="Đã lưu QR";
                }
            };
            layout.Children.Add(save);
            enlarged=new Window{Owner=View,Icon=View.Icon,Title="Nhà Mình · Mã QR",FontFamily=View.FontFamily,Content=layout,ShowInTaskbar=false,SizeToContent=SizeToContent.WidthAndHeight,WindowStartupLocation=WindowStartupLocation.CenterOwner,ResizeMode=ResizeMode.NoResize,Background=Brushes.White};
            enlarged.Closed+=(s,e)=>enlarged=null;
            enlarged.KeyDown+=(s,e)=>{if(e.Key==System.Windows.Input.Key.Escape&&enlarged!=null)enlarged.Close();};
            enlarged.Show();
        }

        bool SaveCode(string path,FileMode mode) {
            var data=Get<Image>("Qr").Source as BitmapSource;
            if(data==null||online.Length==0||!path.EndsWith(".png",StringComparison.OrdinalIgnoreCase))return false;
            try {
                var png=new PngBitmapEncoder();
                png.Frames.Add(BitmapFrame.Create(data));
                using(var output=File.Open(path,mode,FileAccess.Write,FileShare.None))png.Save(output);
                return true;
            } catch(IOException) { }
            catch(UnauthorizedAccessException) { }
            catch(ArgumentException) { }
            catch(NotSupportedException) { }
            Detail("Chưa lưu được ảnh QR. Chọn thư mục khác hoặc dùng Sao chép link.",true);
            return false;
        }
        void ClearLink() {
            Get<Border>("SetupCard").Visibility=Visibility.Visible;
            if(enlarged!=null)enlarged.Close();
            resetCopy.Stop();
            Get<Button>("Copy").Content="Sao chép link";

            online="";
            Get<Button>("Login").Visibility=Visibility.Collapsed;
            if(Get<Grid>("Share").IsVisible && View.WindowState==WindowState.Normal && Math.Abs(View.Height-684)<2)View.Height=Math.Min(598,SystemParameters.WorkArea.Height-24);
            Text("Url","");
            Get<Image>("Qr").Source=null;
            Get<Grid>("Share").Visibility=Visibility.Collapsed;
        }
        void FitLink() {
            Get<Border>("SetupCard").Visibility=Visibility.Collapsed;
            var share=Get<Grid>("Share");
            share.Visibility=Visibility.Visible;
            // Gỡ trạng thái thu gọn của khung trước khi thay đổi chiều cao cửa sổ.
            share.InvalidateMeasure();
            Get<Border>("AccessCard").InvalidateMeasure();
            View.UpdateLayout();
            View.Height=Math.Min(SystemParameters.WorkArea.Height-18,Math.Max(View.Height,684));
            if(View.IsVisible && !Double.IsNaN(View.Top) && View.Top+View.Height>SystemParameters.WorkArea.Bottom)
                View.Top=Math.Max(SystemParameters.WorkArea.Top,SystemParameters.WorkArea.Bottom-View.Height-6);
            View.UpdateLayout();
            share.BringIntoView();
        }
        void OpenInEdge(string url) {
            if(testing || String.IsNullOrEmpty(url))return;
            if(!ValidOnline(url)&&!ValidLocal(url))return;
            try {
                string edge=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"Microsoft","Edge","Application","msedge.exe");
                if(!File.Exists(edge))edge=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),"Microsoft","Edge","Application","msedge.exe");
                if(File.Exists(edge))Process.Start(new ProcessStartInfo(edge,url){UseShellExecute=true});
                else Process.Start(new ProcessStartInfo(url){UseShellExecute=true});
            } catch(Win32Exception) { Detail("Không mở được trình duyệt. Truy cập "+url,true); }
        }
        bool ValidOnline(string url) {
            return Regex.IsMatch(url,@"\Ahttps://[a-z0-9][a-z0-9-]{1,61}[a-z0-9]\.trycloudflare\.com/#[a-zA-Z0-9_-]{32}\z")
                || Regex.IsMatch(url,@"\Ahttps://[a-z0-9][a-z0-9-]{2,55}[a-z0-9]-(?!11434\.)[1-6][0-9]{4}\.[a-z0-9]{2,12}\.devtunnels\.ms/#[a-zA-Z0-9_-]{32}\z")
                || Regex.IsMatch(url,@"\Ahttps://[a-z0-9-]+-7861\.[a-z0-9]+\.devtunnels\.ms/\z");
        }
        bool ValidLocal(string url) {return Regex.IsMatch(url,@"^http://127\.0\.0\.1:786[0-3]/?$");}
        void ToggleShare() {
            if(suppress||ending||linkPending)return;
            if(!active) {UpdateOptions();return;}
            if(!testing)app.RememberShare(LinkOption);
            Get<Button>("Login").Visibility=Visibility.Collapsed;
            if(!String.IsNullOrEmpty(online)) {
                reconnect=LinkOption>0;
                linkPending=true;
                remote.IsEnabled=false;
                ClearLink();
                Text("RemoteHint","Đang ngắt link cũ…");
                Send("disconnect");
            } else if(LinkOption>0)Connect();
        }
        void Connect() {
            if(!active||ending||LinkOption==0)return;
            linkPending=true;
            remote.IsEnabled=false;
            Text("RemoteHint",LinkOption==1?"Đang cấp link khách…":"Đang mở web riêng…");
            Send(LinkOption==1?"guest":"connect");
        }

        void Send(string command) {
            try {
                if(worker!=null&&!worker.HasExited) {
                    worker.StandardInput.WriteLine(command);
                    worker.StandardInput.Flush();
                }
            } catch(IOException) { } catch(InvalidOperationException) { }
        }
        void Change(Action fn) {
            if(!View.Dispatcher.HasShutdownStarted) View.Dispatcher.BeginInvoke(fn);
        }
        static string Item(Dictionary<string,string> data,string key) {
            string val;
            return data.TryGetValue(key,out val)?(val??""):"";
        }
        void Event(string line) {
            if(!busy || String.IsNullOrEmpty(line) || line.Length>100000)return;
            Dictionary<string,string> data;
            try{data=new JavaScriptSerializer().Deserialize<Dictionary<string,string>>(line);}
            catch(ArgumentException){return;}catch(InvalidOperationException){return;}
            if(data==null)return;
            string status=Item(data,"kind"),url=Item(data,"url"),detail=Item(data,"text");
            if(ending && status!="warning")return;
            switch(status) {
                case "progress": Detail(detail);break;
                case "error": Error(detail);break;
                case "warning": lastWarning=detail;Detail(detail,true);break;
                case "local":
                    if(!ValidLocal(url))return;
                    active=true;
                    local=url;
                    Badge("Đang chạy",2);
                    run.IsEnabled=true;
                    run.Content="Mở chat trong Edge  ↗";
                    Text("TitleText","Trợ lý đã sẵn sàng");
                    Text("Intro",Item(data,"engine")+"  ·  "+Item(data,"search"));
                    Detail("Web trên máy   ·   "+url+"   ·   Đóng cửa sổ sẽ tắt hệ thống.");
                    Text("RemoteHint",LinkOption==1?"Đang tạo link khách…":LinkOption==2?"Đang mở web Microsoft…":"Web chỉ chạy trên máy này.");
                    remote.IsEnabled=LinkOption==0;
                    OpenInEdge(local);
                    if(Ready!=null)Ready();
                    break;
                case "connecting":
                    linkPending=true;
                    remote.IsEnabled=false;
                    Text("RemoteHint",detail.Length>0?detail:LinkOption==1?"Đang chuẩn bị link khách…":"Đang kiểm tra quyền truy cập Microsoft…");
                    break;
                case "online":
                    if(!ValidOnline(url)||!active)return;
                    ShowLink(url,Item(data,"qr"));
                    break;
                case "offline":
                    ClearLink();
                    linkPending=false;
                    if(reconnect) {
                        reconnect=false;
                        Connect();
                        break;
                    }
                    if(Item(data,"login")=="yes") Get<Button>("Login").Visibility=Visibility.Visible;
                    Switch(0);
                    remote.IsEnabled=active;
                    Text("RemoteHint",String.IsNullOrEmpty(detail)?"Đã ngắt link. Web trên máy này vẫn chạy.":detail);
                    break;
            }
        }
        void ShowLink(string url,string qr) {
            online=url;
            bool guest=url.Contains("/#");
            bool msGuest=guest&&url.Contains(".devtunnels.ms/");
            Switch(guest?1:2);
            Text("RemoteHint",msGuest?"Quét mã rồi nhấn Continue nếu Microsoft hỏi.":guest?"Quét bằng camera, dùng được Wi-Fi và 4G.":"Đăng nhập bằng tài khoản đã tạo link.");
            Text("Url",msGuest?"Link khách · Microsoft":guest?"Link khách · Cloudflare":"Web riêng đã sẵn sàng");
            Text("LinkInfo",guest?"Ai có link đều vào chat được mà không cần tài khoản. Ngắt link hoặc tắt ứng dụng để kết thúc.":"Quét QR rồi đăng nhập trên thiết bị của bạn.");
            Get<Image>("Qr").Source=null;
            try {
                if(qr.Length>0)Get<Image>("Qr").Source=Assets.Image(new MemoryStream(Convert.FromBase64String(qr)));
            } catch(FormatException) { }
            catch(NotSupportedException) { }
            var bitmap=Get<Image>("Qr").Source as BitmapSource;
            bool ok=bitmap!=null;
            if(ok) {
                var square=Get<Image>("Qr");
                square.Width=square.Height=Math.Min(244,bitmap.PixelWidth/2);
                if(guest && !String.IsNullOrEmpty(ExportQR)) {
                    SaveCode(ExportQR,FileMode.CreateNew);
                    ExportQR=null;
                }
            }
            Get<Border>("QrFrame").Visibility=ok?Visibility.Visible:Visibility.Collapsed;
            if(!ok)Text("RemoteHint","Dùng nút Sao chép link để mở trên thiết bị khác.");
            FitLink();
            if(!testing)app.RememberShare(LinkOption);
            remote.IsEnabled=true;
            linkPending=false;
        }

        void Error(string text) {
            lastError=text;
            failed=true;
            Detail(text,true);
        }
        public async void Start() {
            if(busy)return;
            string chosen=Mode;
            bool withData=dense.IsChecked==true;
            int onlineMode=LinkOption;
            reconnect=false;
            busy=true;
            active=false;
            failed=false;
            lastError=lastWarning="";
            ending=false;
            run.IsEnabled=false;
            stop.IsEnabled=true;
            run.Content="Đang khởi động…";
            mode.IsEnabled=dense.IsEnabled=remote.IsEnabled=false;
            pending=new CancellationTokenSource();
            var token=pending.Token;
            Badge("Đang bật",1);
            Detail("Đang kiểm tra thành phần ứng dụng…");
            Text("TitleText","Đang khởi động");
            Text("Intro","Bạn có thể tắt hệ thống ngay trong cửa sổ này.");
            Action<string> say=text=>Change(()=>{if(!ending&&busy&&!active)Detail(text);});
            try {
                await Task.Run(()=>{
                    app.PrepareFiles();
                    app.Dependencies(false,token,say);
                    if(chosen=="gguf")app.Dependencies(true,token,say);
                    token.ThrowIfCancellationRequested();
                    if(!testing){app.Remember();app.RememberShare(onlineMode);}
                },token);
                token.ThrowIfCancellationRequested();
                string args="-m tools.desktop "+chosen+(withData?" --dense":"")+(onlineMode==1?" --guest":onlineMode==2?" --online":"");
                worker=new Process();
                worker.StartInfo=app.Command(args);
                var current=worker;
                worker.OutputDataReceived+=(s,e)=>{if(e.Data!=null)Change(()=>{if(worker==current)Event(e.Data);});};
                worker.ErrorDataReceived+=(s,e)=>{};
                worker.Start();
                worker.BeginOutputReadLine();
                worker.BeginErrorReadLine();
                await Task.Run(()=>current.WaitForExit());
                if(!ending&&!failed) Error("Phiên đã dừng ngoài dự kiến. Kiểm tra bộ chạy và nhấn Chạy lại.");
            } catch(OperationCanceledException) { ending=true; }
            catch(SetupException e) {Error(e.Message);}
            catch(UnauthorizedAccessException) {Error("Không ghi được bộ chạy. Hãy đặt ứng dụng ở thư mục có quyền ghi.");}
            catch(IOException) {Error("Không chuẩn bị được tệp chạy. Kiểm tra dung lượng và quyền ghi.");}
            catch(Win32Exception) {Error("Windows chưa khởi động được bộ chạy. Kiểm tra tệp và thử lại.");}
            finally {
                bool warned=failed&&!ending;
                if(worker!=null) {worker.Dispose();worker=null;}
                if(pending!=null){pending.Dispose();pending=null;}
                busy=active=linkPending=ending=false;
                local="";
                ClearLink();
                run.IsEnabled=mode.IsEnabled=dense.IsEnabled=true;
                stop.IsEnabled=false;
                Badge(warned?"Cần kiểm tra":"Đã tắt",warned?3:0);
                Text("TitleText","Trợ lý thiết bị");
                Text("Intro","Hỏi về máy giặt, điều hòa hoặc gửi ảnh mã lỗi.");
                if(!warned)Detail(lastWarning.Length>0?lastWarning:"Đã dừng phiên này. Các ứng dụng có sẵn trên máy vẫn được giữ.",lastWarning.Length>0);
                UpdateOptions();
                if(Finished!=null)Finished();
                if(closing)View.Close();
            }
        }

        public async void Stop() {
            if(ending||!busy)return;
            ending=true;
            run.IsEnabled=stop.IsEnabled=remote.IsEnabled=false;
            run.Content="Đang tắt…";
            Badge("Đang tắt",1);
            Text("TitleText","Đang tắt hệ thống");
            Text("Intro","Đang giải phóng tài nguyên của ứng dụng.");
            if(LinkOption>0)Text("RemoteHint","Đang ngắt link…");
            Detail("Đang ngắt kết nối và giải phóng web của phiên này…");
            ClearLink();
            pending.Cancel();
            Process current=worker;
            Send("stop");
            if(current==null)return;
            await Task.Delay(16000);
            if(worker!=current||!ending)return;
            try {
                if(!current.HasExited) current.Kill();
            } catch(InvalidOperationException) { }
        }
        // Chỉ dùng ở chế độ kiểm tra ngoại tuyến. Không mở máy chủ hay tạo mã mời thật.
        public void CaptureLayout(string folder) {
            if(!testing||busy)throw new InvalidOperationException();
            var fixture=new FileInfo(Path.Combine(folder,"fixture.png"));
            if(fixture.Length>100000)throw new InvalidDataException();
            ShowLink("https://"+"thu-hien-thi-53690"+".sea.devtunnels.ms/#"+new string('x',32),
                Convert.ToBase64String(File.ReadAllBytes(fixture.FullName)));
            Capture(Path.Combine(folder,"guest.png"));
            View.Width=View.MinWidth;
            Capture(Path.Combine(folder,"narrow.png"));
            ClearLink();
            Capture(Path.Combine(folder,"offline.png"));
        }

        public void Capture(string path) {
            View.UpdateLayout();
            var shot=new RenderTargetBitmap((int)View.ActualWidth,(int)View.ActualHeight,96,96,PixelFormats.Pbgra32);
            shot.Render(View);
            var png=new PngBitmapEncoder();
            png.Frames.Add(BitmapFrame.Create(shot));
            using(var output=File.Create(path))png.Save(output);
        }
    }

    public static class Entry {
        [STAThread]
        public static int Main(string[] args) {
            bool check=Array.IndexOf(args,"--verify")>=0;
            bool auto=Array.IndexOf(args,"--start")>=0;
            bool created;
            using(var mutex=new Mutex(true,check?null:@"Local\NhaMinh.Control.2",out created))
            using(var signal=new EventWaitHandle(false,EventResetMode.AutoReset,check?null:@"Local\NhaMinh.Show.2")) {
                if(!created&&!check){signal.Set();return 0;}
                string qa=check?Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"work","verify-win"):null;
                int exit=0;
                try {
                    bool reached=false;
                    if(check) {
                        Directory.CreateDirectory(qa);
                        foreach(string file in new[]{"ready.txt","stop.txt","done.txt","error.txt"}) {
                            string status=Assets.Piece(qa,file);
                            if(File.Exists(status))File.Delete(status);
                        }
                    }
                    var application=new Application();
                    var ui=new Controller(new Install(qa),check);
                    // Xuất ảnh theo yêu cầu của người chạy. Mặc định mã mời chỉ nằm trong RAM.
                    int export=Array.IndexOf(args,"--save-qr");
                    if(auto&&!check&&export>=0&&export+1<args.Length)ui.ExportQR=args[export+1];
                    if(!check) {
                        var wait=ThreadPool.RegisterWaitForSingleObject(signal,(s,t)=>ui.View.Dispatcher.BeginInvoke((Action)(()=>{
                            if(ui.View.WindowState==WindowState.Minimized)ui.View.WindowState=WindowState.Normal;
                            ui.View.Activate();
                        })),null,Timeout.Infinite,false);
                        ui.View.Closed+=(s,e)=>wait.Unregister(null);
                    }
                    if(check) {
                        exit=2;
                        ui.View.ShowInTaskbar=false;
                        ui.View.ShowActivated=false;
                        ui.View.WindowStartupLocation=WindowStartupLocation.Manual;
                        ui.View.Left=-9000;
                        ui.View.Top=-9000;
                        ui.Ready+=()=>{
                            reached=true;
                            File.WriteAllText(Path.Combine(qa,"ready.txt"),ui.CurrentUrl);
                            ui.Capture(Path.Combine(qa,"running.png"));
                            var timer=new DispatcherTimer {Interval=TimeSpan.FromMilliseconds(350)};
                            int tick=0;
                            timer.Tick+=(s,e)=>{
                                if(File.Exists(Path.Combine(qa,"stop.txt"))||++tick>230){timer.Stop();ui.Stop();}
                            };
                            timer.Start();
                        };
                        ui.Finished+=()=>{
                            exit=String.IsNullOrEmpty(ui.Result)&&reached?0:2;
                            File.WriteAllText(Path.Combine(qa,"done.txt"),exit==0?"OK":ui.Result);
                            ui.Capture(Path.Combine(qa,"stopped.png"));
                            ui.View.Close();
                        };
                    }
                    ui.View.ContentRendered+=(s,e)=>{
                        if(check&&Array.IndexOf(args,"--layout")>=0) {
                            ui.CaptureLayout(qa);
                            exit=0;
                            ui.View.Close();
                            return;
                        }
                        if(check) ui.Capture(Path.Combine(qa,"initial.png"));
                        if(auto||check)ui.Start();
                    };
                    application.Run(ui.View);
                } catch(Exception e) {
                    if(check)File.WriteAllText(Path.Combine(qa,"error.txt"),e.ToString());
                    else MessageBox.Show("Chưa thể mở ứng dụng. Hãy kiểm tra quyền đọc, ghi thư mục và cài đặt .NET Framework 4.8.","Nhà Mình",MessageBoxButton.OK,MessageBoxImage.Warning);
                    return 1;
                }
                return exit;
            }
        }
    }
}
