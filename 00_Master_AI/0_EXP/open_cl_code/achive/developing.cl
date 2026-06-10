float determinant(__global float* matrix, int n, int stride) {
    if (n == 1) {
        return matrix[0];
    }

    float det = 0.0f;
    int sign = 1;

    for (int col = 0; col < n; col++) {
        // Вычисляем определитель подматрицы, используя оригинальный массив
        float subdet = 0.0f;
        int sub_row_index = 0;

        for (int i = 1; i < n; i++) { // Пропускаем первую строку
            for (int j = 0; j < n; j++) {
                if (j == col) continue; // Пропускаем текущий столбец
                subdet += sign * determinant(
                    matrix + stride * i + ((j < col) ? j : j - 1),
                    n - 1,
                    stride);
            }
        }

        det += sign * matrix[col] * subdet;
        sign = -sign;
    }

    return det;
}

void cofactor_matrix(__global float* matrix, __global float* cofactors, int n) {
    int stride = n; // Ширина исходной матрицы

    for (int row = 0; row < n; row++) {
        for (int col = 0; col < n; col++) {
            // Вычисляем минор для элемента (row, col)
            float subdet = 0.0f;

            // Считаем минор с помощью функции determinant
            subdet = determinant(matrix, n - 1, stride, row, col); 
            
            // Учитываем знак
            cofactors[row * n + col] = ((row + col) % 2 == 0 ? 1 : -1) * subdet;
        }
    }
}