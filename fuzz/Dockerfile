# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
################################################################################

FROM gcr.io/oss-fuzz-base/base-builder

# Install build dependencies
RUN apt-get update && apt-get install -y \
    make \
    wget \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

# Clone the mrustc repository
RUN git clone --depth 1 https://github.com/thepowersgang/mrustc.git $SRC/mrustc

# Set working directory
WORKDIR $SRC/mrustc

# Create fuzz directory and copy all fuzzer sources
RUN mkdir -p fuzz

# Copy all fuzzer harnesses
COPY fuzz_lexer.cpp fuzz/
COPY fuzz_hir_deserialise.cpp fuzz/
COPY fuzz_expr_parser.cpp fuzz/

# Copy all fuzzer stubs (different fuzzers may need different stubs)
COPY fuzzer_stubs.cpp fuzz/
COPY fuzzer_stubs_expr_parser.cpp fuzz/

# Copy seed corpus archives for all fuzzers
COPY fuzz_lexer_seed_corpus.zip fuzz/
COPY fuzz_hir_deserialise_seed_corpus.zip fuzz/
COPY fuzz_expr_parser_seed_corpus.zip fuzz/

# Copy fuzzer options and dictionaries (only lexer has these currently)
COPY fuzz_lexer.options fuzz/
COPY fuzz_lexer.dict fuzz/

# Copy build script to $SRC (required by OSS-Fuzz)
COPY build.sh $SRC/
