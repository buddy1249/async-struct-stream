import pytest
from consumer import CustomInt, DeserializationResult


def test_wrong_input_type():
    """
    Тест на некорректные типы данных.
    Обычная текстовая строка вместо байтовой 
    должна ронять программу с ошибкой TypeError,
    не допуская появления скрытых багов.
    """
    receiver = CustomInt(size=1)    
    with pytest.raises(TypeError):
        receiver.from_bin("не байты")  # type: ignore


def test_empty_bytes():
    """
    Тест на пустую строку.
    Если из сети пришел абсолютно пустой пакет, 
    программа выбросит исключение ValueError
    """
    receiver = CustomInt(size=1)
    with pytest.raises(ValueError) as exc_info:
        receiver.from_bin(b'')
    assert "Недостаточно байт!" in str(exc_info.value)


def test_max_byte_value():
    """
    Тест на корректную интерпретацию 1 байта.    
    Гарантирует, что байт b'\xff' (все биты равны 1) корректно 
    интерпретируется как число 255 (unsigned), а не как -1 (signed).
    Также подтверждает, что при этом успешно отсекается остаток байт.
    """
    receiver = CustomInt(size=1)
    result = receiver.from_bin(b'\xff\xaa\xbb')
    
    assert result.value == 255
    assert result.remaining_bytes == b'\xaa\xbb'

