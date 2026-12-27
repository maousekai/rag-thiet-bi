"""Bản hai cột để tương thích với các ứng dụng gọi Gradio Client."""

import os

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import gradio as gr

from .base import BRANDS, MODELS, ROOT
from .interaction import Interaction
from .view import EMPTY, header, library, show


def build(assistant, mode, backend):
    ui = Interaction(assistant)
    with gr.Blocks(
        title="Sổ tay nhà mình · Tra cứu thiết bị",
        analytics_enabled=False,
        delete_cache=(900, 900),
    ) as app:
        current = gr.State(None)
        scan = gr.State(None)
        gr.HTML(header(mode, backend), container=False)
        with gr.Row(equal_height=False, elem_id="columns"):
            with gr.Column(scale=10, min_width=305, elem_id="searchcard"):
                with gr.Tabs(elem_id="inputs"):
                    with gr.Tab("Nhập câu hỏi"):
                        query = gr.Textbox(
                            label="Mã lỗi hoặc hiện tượng",
                            max_length=1200,
                            placeholder="Ví dụ: Máy giặt Samsung báo 4C",
                            lines=3,
                            max_lines=5,
                            elem_id="query",
                        )
                        with gr.Row():
                            brand = gr.Dropdown(
                                BRANDS, label="Hãng", value=None, filterable=False
                            )
                            model = gr.Dropdown(
                                sorted(MODELS),
                                label="Model (nếu biết)",
                                allow_custom_value=True,
                                value=None,
                            )
                        go = gr.Button(
                            "Tra cứu hướng dẫn", variant="primary", elem_id="lookup"
                        )
                        search_pages = gr.Button(
                            "Tìm trang trong sách", size="sm", elem_id="findpages"
                        )
                        gr.HTML(
                            '<span class="suggest">Thử một tình huống</span>',
                            container=False,
                        )
                        with gr.Row(elem_id="samples"):
                            examples = [
                                gr.Button(t, size="sm", min_width=92)
                                for t in ("Samsung 4C", "LG CL", "Daikin U4")
                            ]
                    with gr.Tab("Đọc từ ảnh"):
                        image = gr.Image(
                            label="Màn hình hoặc tem máy",
                            type="pil",
                            sources=["upload", "clipboard"],
                            height=190,
                            buttons=[],
                            placeholder="Thả ảnh vào đây hoặc bấm để chọn",
                        )
                        gr.Markdown(
                            "Chỉ gửi ảnh thiết bị. Che số sê-ri và dữ liệu cá nhân."
                            if backend != "api"
                            else "**Ảnh sẽ gửi tới API đã cấu hình.** Hãy che thông tin riêng tư."
                        )
                        with gr.Row():
                            analyze = gr.Button("Đọc ảnh", variant="primary")
                            demo_photo = gr.Button("Dùng ảnh mẫu LG")

                        note = gr.Markdown(
                            "Đọc ảnh xong, hãy đối chiếu và sửa lại mã trước khi xác nhận."
                        )
                        with gr.Row():
                            photo_brand = gr.Dropdown(
                                BRANDS, value=None, label="Hãng trên máy"
                            )
                            photo_model = gr.Textbox(
                                label="Model trên tem", max_lines=1, max_length=60
                            )
                        codes = gr.Textbox(
                            label="Mã đã kiểm tra",
                            max_length=100,
                            placeholder="Nếu có nhiều mã, ngăn bằng dấu phẩy",
                        )
                        pick = gr.Radio(
                            [], visible=False, label="Chọn đúng mã trên máy"
                        )
                        proceed = gr.Button("Xác nhận mã và tra cứu", variant="primary")
                        flash = gr.Button("Chỉ có đèn nháy, không có mã", size="sm")
                reset = gr.Button("Xóa và tra máy khác", size="sm", elem_id="again")
            with gr.Column(scale=12, min_width=305, elem_id="outputcard"):
                result = gr.HTML(EMPTY, container=False, elem_id="resultarea")
                with gr.Row(elem_id="follow"):
                    done = gr.Button("Đã hết lỗi")
                    next_step = gr.Button("Chưa hết", variant="primary")
        gr.HTML(
            '<div class="strip"><b>Lưu ý an toàn</b> Nếu có khói, mùi khét, tia lửa, điện giật hoặc nước gần ổ điện, hãy tránh xa thiết bị. Chỉ ngắt cầu dao khi có thể làm an toàn.</div>',
            container=False,
        )
        with gr.Accordion(
            "Tủ sách hướng dẫn   ·   10 PDF", open=False, elem_id="shelf"
        ):
            gr.HTML(library())
        if backend == "api":
            gr.Markdown(
                "Đang dùng API bên ngoài do bạn cấu hình. Dữ liệu có thể được gửi tới nhà cung cấp."
            )
        out = [current, result]

        def display(r):
            # Nút tiếp theo phụ thuộc vào chính nội dung đã render, kể cả khi ảnh là lượt đầu.
            return r, show(r)

        def lookup(text, b, m):
            return display(ui.lookup(text, b, m))

        go.click(lookup, [query, brand, model], out, api_name="lookup")
        search_pages.click(
            lambda t, b, m: display(ui.pages(t, b, m)),
            [query, brand, model],
            out,
            api_name="pages",
        )
        query.submit(lookup, [query, brand, model], out, api_visibility="private")
        for button, text in zip(
            examples,
            [
                "Máy giặt Samsung báo 4C",
                "Máy giặt LG hiện CL",
                "Điều hòa Daikin báo U4",
            ],
            strict=True,
        ):

            def sample(t=text):
                return t, None, None, *lookup(t, None, None)

            button.click(
                sample, [], [query, brand, model, *out], api_visibility="private"
            )

        def analyze_image(im, b, text):
            x, r = ui.read(im, b, text)
            if not x:
                return (
                    None,
                    None,
                    "",
                    "",
                    "Đã dừng đọc ảnh." if r.danger else r.text,
                    gr.update(visible=False),
                    *display(r),
                )
            return (
                x,
                x.brand or None,
                x.model,
                ", ".join(x.codes),
                x.message,
                gr.update(choices=x.options, value=None, visible=bool(x.options)),
                *display(r),
            )

        scan_outputs = [scan, photo_brand, photo_model, codes, note, pick, *out]
        analyze.click(
            analyze_image,
            [image, photo_brand, query],
            scan_outputs,
            api_name="read_panel",
        )

        def example_photo():
            from PIL import Image

            with Image.open(ROOT / "examples/panel.png") as demo:
                return demo.copy()

        demo_photo.click(example_photo, [], image, api_visibility="private")
        image.change(
            lambda: (
                None,
                None,
                "",
                "",
                "Bấm Đọc ảnh để bắt đầu.",
                gr.update(visible=False),
                *display(None),
            ),
            [],
            scan_outputs,
            api_visibility="private",
        )

        def choose_code(value, seen):
            return ", ".join(dict.fromkeys([*(seen.codes if seen else []), value]))

        pick.input(choose_code, [pick, scan], codes, api_visibility="private")

        def confirm_image(x, b, m, c, text):
            return display(ui.commit(x, b, m, c, text))

        proceed.click(
            confirm_image,
            [scan, photo_brand, photo_model, codes, query],
            out,
            api_name="confirm_panel",
        )
        flash.click(
            lambda b, t, m, c: display(ui.blink(b, t, m, c)),
            [photo_brand, query, photo_model, codes],
            out,
            api_visibility="private",
        )

        def advance(r, t, m, pm, c, solved):
            return display(ui.advance(r, solved, t, m, pm, c))

        follow_inputs = [current, query, model, photo_model, codes]
        done.click(
            lambda r, t, m, pm, c: advance(r, t, m, pm, c, True),
            follow_inputs,
            out,
            api_visibility="private",
        )
        next_step.click(
            lambda r, t, m, pm, c: advance(r, t, m, pm, c, False),
            follow_inputs,
            out,
            api_name="next_step",
        )
        reset.click(
            lambda: (
                "",
                None,
                None,
                None,
                None,
                None,
                "",
                "",
                "",
                gr.update(visible=False),
                *display(None),
            ),
            [],
            [query, brand, model, image, *scan_outputs],
            api_visibility="private",
        )
    return app
