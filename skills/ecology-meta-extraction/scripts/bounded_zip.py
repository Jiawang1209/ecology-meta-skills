"""Restricted ZIP member integrity over actual STORE/raw-DEFLATE bytes.

ZipExtFile caps output at the directory's declared uncompressed size. This reader
instead checks local structure, complete compressed stream, actual output/CRC and
incremental budgets. No extraction, encryption, ZIP64 or other methods supported.
"""
import struct
import zipfile
import zlib


class ZipIntegrityError(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise ZipIntegrityError(message)


def _extra(body):
    offset=0
    while offset < len(body):
        _require(offset+4 <= len(body),'Truncated ZIP extra field')
        kind,size=struct.unpack_from('<HH',body,offset);offset+=4
        _require(offset+size <= len(body),'Truncated ZIP extra payload')
        _require(kind != 1,'ZIP64 is outside the restricted ZIP reader')
        offset+=size


class StrictZipReader:
    """One sequential reader per opened ZipFile and prevalidated entry list.

    Callers still apply their existing path/type/directory checks. This class
    independently verifies local names, spans and supported structures before any
    payload inflation. usage counts actual decompressed bytes, including opaque
    non-XML parts and directories, without changing legacy inventory semantics.
    """
    def __init__(self, archive, entries, limits):
        self.archive=archive;self.entries=entries;self.limits=limits
        self.files_checked=0;self.bytes_checked=0;self._members={};self._read=set()
        _require(len(entries) <= limits['max_files'],'ZIP exceeds max_files')
        # Reuse ZipFile's EOF-anchored end-record parser: ZIP64 may appear only
        # at archive level even when every member uses classic sizes/headers.
        # Do not search payload or comment bytes for arbitrary ZIP64 signatures.
        end = zipfile._EndRecData(archive.fp)
        _require(end is not None and end[zipfile._ECD_SIGNATURE] == zipfile.stringEndArchive,
                 'ZIP64 archive end records are outside the restricted ZIP reader')
        # ZipFile has already parsed the central directory. Its absolute start
        # bounds every local record; never let payload/header spans enter it.
        central=archive.start_dir
        _require(type(central) is int and 0 <= central < 0xffffffff,'Unsupported ZIP central directory offset')
        spans=[]
        for entry in entries:
            _require(entry.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),
                     'Only ZIP STORED and DEFLATED members are supported')
            _require(entry.extract_version <= 20,'Unsupported ZIP extraction version/ZIP64')
            _require(not entry.flag_bits & ~0x080e,'Unsupported ZIP member flags/encryption')
            _require(entry.compress_type == zipfile.ZIP_DEFLATED or not entry.flag_bits & 6,
                     'Unsupported STORED compression flags')
            _require(0 <= entry.header_offset < central,'Invalid local ZIP header offset')
            _require(0 <= entry.compress_size < 0xffffffff and 0 <= entry.file_size < 0xffffffff,
                     'ZIP64/invalid member size is unsupported')
            _extra(entry.extra)
            fixed=self._at(entry.header_offset,30,central)
            (signature,version,flags,method,mtime,mdate,crc,csize,size,nlen,xlen)=struct.unpack('<IHHHHHIIIHH',fixed)
            _require(signature == 0x04034b50,'Invalid local ZIP header signature')
            _require(version == entry.extract_version and flags == entry.flag_bits and method == entry.compress_type,
                     'Local/central ZIP version, flags or compression method differ')
            _require(mtime == entry._raw_time,'Local/central ZIP timestamp differs')
            variable=self._at(entry.header_offset+30,nlen+xlen,central)
            encoding='utf-8' if flags & 0x800 else 'cp437'
            try:
                local_name=variable[:nlen].decode(encoding,'strict')
            except UnicodeError as exc:
                raise ZipIntegrityError('Invalid local ZIP filename encoding') from exc
            _require(local_name == entry.orig_filename,'Local/central ZIP member names differ')
            _extra(variable[nlen:])
            descriptor=bool(flags & 8)
            if descriptor:
                _require((crc,csize,size) == (0,0,0),'Descriptor ZIP local size/CRC fields must be zero')
            else:
                _require((crc,csize,size) == (entry.CRC,entry.compress_size,entry.file_size),
                         'Local/central ZIP size or CRC differs')
            start=entry.header_offset+30+nlen+xlen;end=start+entry.compress_size
            _require(end <= central,'Compressed ZIP member overlaps the central directory')
            if entry.compress_type == zipfile.ZIP_STORED:
                _require(entry.compress_size == entry.file_size,'STORED compressed/uncompressed sizes differ')
            if descriptor:
                first=self._at(end,4,central)
                signed=first == b'PK\x07\x08'
                record=self._at(end,16 if signed else 12,central)
                actual=struct.unpack('<III',record[4:] if signed else record)
                _require(actual == (entry.CRC,entry.compress_size,entry.file_size),
                         'ZIP data descriptor differs from central size/CRC')
                end+=len(record)
            _require(entry.header_offset not in self._members,'Overlapping/duplicate local ZIP member')
            self._members[entry.header_offset]=(entry,start)
            spans.append((entry.header_offset,end))
        spans.sort()
        _require(all(a[1] <= b[0] for a,b in zip(spans,spans[1:])),
                 'Overlapping local ZIP header/data/descriptor spans')

    def _at(self, offset, size, end):
        _require(offset >= 0 and size >= 0 and offset+size <= end,'Truncated/overlapping local ZIP structure')
        self.archive.fp.seek(offset)
        body=self.archive.fp.read(size)
        _require(len(body) == size,'Truncated local ZIP structure')
        return body

    def usage(self):
        return dict(files_checked=self.files_checked,bytes_checked=self.bytes_checked)

    def read_member(self, entry):
        identity=entry.header_offset
        _require(identity in self._members and self._members[identity][0] is entry and identity not in self._read,
                 'Unknown/already read ZIP member')
        self._read.add(identity);self.files_checked+=1
        _require(self.files_checked <= self.limits['max_files'],'ZIP exceeds max_files')
        self.archive.fp.seek(self._members[identity][1])
        remaining=entry.compress_size;size=0;crc=0;output=[]
        decoder=zlib.decompressobj(-15) if entry.compress_type == zipfile.ZIP_DEFLATED else None
        pending=b''
        while remaining or pending:
            if not pending:
                pending=self.archive.fp.read(min(65536,remaining))
                _require(bool(pending),'Truncated ZIP compressed member')
                remaining-=len(pending)
            # One extra byte detects violations without inflating a full bomb or
            # allocating beyond the remaining total/member/ratio/declaration cap.
            allowance=min(self.limits['max_member_bytes']-size,
                          self.limits['max_total_bytes']-self.bytes_checked,
                          max(1,entry.compress_size)*self.limits['max_ratio']-size,
                          entry.file_size-size)
            _require(allowance >= 0,'ZIP actual output exceeds budget/declared size')
            if decoder is None:
                chunk=pending[:allowance+1];pending=pending[len(chunk):]
            else:
                chunk=decoder.decompress(pending,allowance+1)
                pending=decoder.unconsumed_tail
            size+=len(chunk);self.bytes_checked+=len(chunk);crc=zlib.crc32(chunk,crc)
            _require(size <= self.limits['max_member_bytes'],'ZIP actual member exceeds max_member_bytes')
            _require(self.bytes_checked <= self.limits['max_total_bytes'],'ZIP actual output exceeds max_total_bytes')
            _require(size <= max(1,entry.compress_size)*self.limits['max_ratio'],'ZIP actual output exceeds max_ratio')
            _require(size <= entry.file_size,'ZIP actual output differs from declared uncompressed size')
            output.append(chunk)
            if decoder is not None and decoder.eof:
                _require(not decoder.unused_data and not pending and not remaining,
                         'ZIP compressed member has trailing bytes or another stream')
                break
        _require(decoder is None or decoder.eof,'ZIP DEFLATE stream did not reach EOF')
        _require(size == entry.file_size,'ZIP actual output size differs from declaration')
        _require(crc == entry.CRC,'ZIP actual output CRC mismatch')
        return b''.join(output)
