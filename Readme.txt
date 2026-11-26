conda create -n paddle-ocr-vl python=3.11 -y 
conda activate paddle-ocr-vl

python -m pip install paddlepaddle-gpu==3.2.1 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/
python -m pip install -U "paddleocr[doc-parser]>=3.6.0" safetensors
python -m pip install "sentencepiece==0.2.1"

verify: python -c "import paddle; print('Paddle:', paddle.__version__); print('Compiled with CUDA:', paddle.is_compiled_with_cuda()); paddle.utils.run_check()"

the model files will be automatically downloaded and saved in `C:\Users\techexpert\.paddlex\official_models\PP-DocLayoutV3`.

Docs:
https://github.com/PADDLEPADDLE/PADDLEOCR
https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.6

cleanup:
conda env remove --name paddle-ocr-vl
rmdir /s /q "%USERPROFILE%\.paddlex\official_models"